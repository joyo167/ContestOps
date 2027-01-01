"""Bounded polling and execution. Computation takes place outside write transactions."""

import json
import os
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import FrameType

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout

from apps.api import schemas as m
from apps.api.auth import digest
from apps.api.commands import assigned, proposal, verify
from apps.api.repository import Fault, Repository
from apps.api.routing import record, text_of
from apps.api.service import comparison, evidence
from apps.api.store import Record, Store, uid
from database.config import dsn
from database.importer import normalize, persist
from database.replay import build, install
from database.seeds.demo import regional, sprint
from intelligence.inference.routing import infer
from packages.domain.models import ValidationError, Verdict
from packages.domain.simulation import Candidate, Correction, simulate

from . import queue as q


def prepare(repo: Repository, j: Record) -> Record:
    c, kind = j["contest"], j["kind"]
    if kind == "replay":
        spec = repo.rows(
            "SELECT seed,population FROM replay_runs WHERE contest=%s AND id=%s",
            c,
            j["resource"],
        )[0]
        return {"projection": build(spec["seed"], spec["population"])}
    if kind == "import":
        return {"batch": normalize(regional() if c == "regional" else sprint())}
    if kind in ("complaint", "classify"):
        report = repo.rows(
            "SELECT problem,owner,subject,description FROM receipts WHERE contest=%s AND id=%s",
            c,
            j["resource"],
        )[0]
        return {
            "owner": report["owner"],
            "problem": report["problem"],
            "prediction": infer(text_of(report)),
            "fingerprint": digest(text_of(report)),
        }
    if kind == "notification":
        return {}
    meta = repo.contest(c)
    if j["snapshot"] != meta.snapshot:
        return {"obsolete": True}
    if kind == "investigation":
        case = repo.rows("SELECT * FROM cases WHERE contest=%s AND id=%s", c, j["case_id"])[0]
        if case["version"] != j["version"]:
            return {"obsolete": True}
        ev = evidence(repo, meta, case["source"])
        snap = repo.freeze(meta)
        source = next(
            (p for p in ev.proposals if p.proposal == "correction-1" and not p.blocked), None
        )
        lines = (
            []
            if not source
            else [
                dict(**r.model_dump(), event=snap.selected[r.attempt].ref.source)
                for r in source.candidates
            ]
        )
        return dict(
            statement=ev.case.version,
            rule=ev.case.rule,
            trace=ev.trace.model_dump() if ev.trace else None,
            attempts=[a.model_dump() for a in ev.attempts],
            candidates=lines,
            blocked="Missing trace"
            if not ev.trace
            else "Ambiguous rule"
            if ev.case.ambiguous
            else None
            if source
            else "No complete synthetic fixture",
        )
    row = repo.rows(
        """SELECT r.result,p.* FROM reviews r JOIN corrections p ON (r.contest,r.proposal)=(p.contest,p.id)
        WHERE r.contest=%s AND r.id=%s""",
        c,
        j["resource"],
    )[0]
    if kind == "impact":
        result = m.Result.model_validate(row["result"])
        return {
            "participants": len(result.changes),
            "moves": result.impact.changed_ranks,
            "changed_scores": result.impact.changed_scores,
            "coverage": len(row["candidates"]),
        }
    snapshot = repo.freeze(meta)
    scope = Correction(c, row["problem"], snapshot.id, row["id"])
    candidates = [
        Candidate(scope, snapshot.selected[x["attempt"]].ref, Verdict(x["verdict"]))
        for x in row["candidates"]
    ]
    run = simulate(snapshot, scope, candidates)
    return m.Result(
        snapshot=snapshot.id,
        proposal=row["id"],
        **comparison(run.original, run.trial, run.impact),
    ).model_dump()


def commit(s: Store, j: Record, out: Record) -> None:
    c, user, kind, key = j["contest"], j["actor"], j["kind"], j["resource"]
    s.lock(c)
    q.guard(s, j)
    case: Record = {}
    if j["case_id"]:
        case = s.one(
            "SELECT * FROM cases WHERE contest=%s AND id=%s FOR UPDATE", c, j["case_id"]
        )
    if (
        out.get("obsolete")
        or (j["snapshot"] and s.current(c) != j["snapshot"])
        or (case and (case["version"] != j["version"] or case["state"] != "Investigating"))
    ):
        q.end(s, j, "Superseded", "Input changed")
        return
    if kind in ("classify", "replay", "import", "investigation", "simulation", "impact"):
        director = kind in ("classify", "replay", "import", "investigation") and s.find(
            """SELECT login FROM memberships JOIN accounts USING(login)
             WHERE contest=%s AND login=%s AND authority='director' AND memberships.enabled AND accounts.enabled FOR SHARE""",
            c,
            user,
        )
        if not director and not (
            case and case["setter"] == user and assigned(s, c, user, case["problem"])
        ):
            q.end(s, j, "Superseded", "Permission changed")
            return
    output: Record = {}
    if kind == "notification":
        s.execute(
            "INSERT INTO inbox(contest,event) VALUES(%s,%s) ON CONFLICT DO NOTHING",
            c,
            key,
        )
    elif kind == "classify":
        record(s, j, out)
    elif kind == "complaint":
        record(s, j, out)
        q.notify(
            s,
            c,
            user,
            out["owner"],
            "Receipt " + key[:8] + " · Report queued for staff review on " + out["problem"],
        )
    elif kind == "replay":
        install(s, key, out["projection"])
        output = {"run": key}
    elif kind == "import":
        snap = persist(s.db, *out["batch"])
        output = {"snapshot": snap.id, "attempts": len(snap.attempts)}
    elif kind == "investigation":
        s.execute(
            "INSERT INTO evidence_versions VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            c,
            key,
            case["id"],
            case["version"],
            case["problem"],
            case["source"],
            out["statement"],
            j["snapshot"],
            Jsonb(out),
        )
        output = {"evidence": key, "blocked": out["blocked"]}
    else:
        r = s.one("SELECT * FROM reviews WHERE contest=%s AND id=%s FOR UPDATE", c, key)
        p = proposal(s, c, case, r["proposal"])
        verify(s, c, case, p)
        if kind == "simulation":
            s.execute(
                "UPDATE reviews SET state='Scored',result=%s WHERE contest=%s AND id=%s",
                Jsonb(out),
                c,
                key,
            )
            output["impact_job"] = q.enqueue(s, c, user, "impact", key, case, j["snapshot"])
        else:
            s.execute(
                "UPDATE reviews SET state='Calculated',report=%s WHERE contest=%s AND id=%s",
                Jsonb(out),
                c,
                key,
            )
            output = out
    if kind not in ("notification", "complaint"):
        s.execute(
            """INSERT INTO audit(contest,actor,action,resource,case_id,after_state,correlation,snapshot)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            c,
            user,
            kind + " completed",
            key,
            j["case_id"],
            Jsonb(output),
            j["id"],
            j["snapshot"],
        )
    q.end(s, j, "Completed", output=output)


def renew(pool: ConnectionPool, j: Record, done: threading.Event, worker: str) -> None:
    while not done.wait(q.BEAT):
        try:
            with pool.connection() as db:
                if not q.heartbeat(Store(db), j):
                    return
                db.execute(
                    "UPDATE workers SET heartbeat=clock_timestamp() WHERE id=%s", (worker,)
                )
        except (psycopg.Error, PoolTimeout):
            return


def process(repo: Repository, j: Record, worker: str = "") -> None:
    done = threading.Event()
    beat = threading.Thread(target=renew, args=(repo.pool, j, done, worker), daemon=True)
    beat.start()
    try:
        try:
            out = prepare(repo, j)
            with repo.pool.connection() as db, db.transaction():
                commit(Store(db), j, out)
        except q.LostLease:
            raise
        except Exception as exc:
            invalid = isinstance(
                exc,
                (
                    ValidationError,
                    Fault,
                    ValueError,
                    KeyError,
                    IndexError,
                    psycopg.IntegrityError,
                ),
            )
            with repo.pool.connection() as db, db.transaction():
                q.end(
                    Store(db),
                    j,
                    "Quarantined" if invalid else "Retry waiting",
                    "Invalid evidence" if invalid else "Execution interrupted",
                )
    except q.LostLease:
        pass
    finally:
        done.set()
        beat.join(timeout=2)


def tick(repo: Repository, worker: str) -> bool:
    with repo.pool.connection() as db, db.transaction():
        j = q.claim(Store(db), worker)
    if not j:
        return False
    print(
        json.dumps(
            {"worker": worker, "job": j["id"], "kind": j["kind"], "attempt": j["attempts"]}
        ),
        flush=True,
    )
    process(repo, j, worker)
    return True


def run(repo: Repository, stop: threading.Event) -> None:
    worker = uid()
    delay = 0.1
    while not stop.is_set():
        try:
            with repo.pool.connection() as db:
                db.execute(
                    "INSERT INTO workers VALUES(%s,clock_timestamp()) ON CONFLICT(id) DO UPDATE SET heartbeat=clock_timestamp()",
                    (worker,),
                )
            if tick(repo, worker):
                delay = 0.1
                continue
        except (psycopg.Error, PoolTimeout):
            print(json.dumps({"worker": worker, "failure": "Storage unavailable"}), flush=True)
        stop.wait(delay)
        delay = min(2.0, delay * 1.5)
    with repo.pool.connection() as db:
        db.execute("DELETE FROM workers WHERE id=%s", (worker,))


def main() -> None:
    concurrency = int(os.getenv("CONTESTOPS_WORKERS", "1"))
    if not 1 <= concurrency <= 4:
        raise ValueError("Use 1-4 workers")
    stop = threading.Event()
    # A signal can interrupt Event.wait while its non-reentrant lock is held.
    closing = False

    def shutdown(signum: int, frame: FrameType | None) -> None:
        nonlocal closing
        closing = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, shutdown)
    with (
        ConnectionPool(
            dsn(),
            min_size=1,
            max_size=2 * concurrency + 1,
            kwargs={"autocommit": True},
            open=False,
        ) as pool,
        ThreadPoolExecutor(concurrency) as executor,
    ):
        print("Worker ready", flush=True)
        futures = [executor.submit(run, Repository(pool), stop) for _ in range(concurrency)]
        while not closing and not any(f.done() for f in futures):
            time.sleep(0.15)
        stop.set()
        for f in futures:
            f.result()


if __name__ == "__main__":
    main()
