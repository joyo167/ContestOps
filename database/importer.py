"""Read-only synthetic interchange. Validate the whole envelope before opening a transaction."""

import hashlib
import json
import re
from pathlib import Path
from typing import Literal

import psycopg
from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as InvalidEnvelope

from database.config import dsn
from packages.contracts.inputs import instant, parse_snapshot
from packages.domain.models import Diagnostic, ValidationError, require
from packages.domain.snapshot import Snapshot


class Export(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    source: Literal["synthetic-v1"]
    title: str = Field(min_length=1, max_length=100)
    minutes: int = Field(ge=1, le=1440)
    observed: str
    problems: dict[str, str]
    snapshot: dict[str, object]


def normalize(data: object) -> tuple[Export, Snapshot]:
    try:
        batch = Export.model_validate(data)
    except InvalidEnvelope as exc:
        raise ValidationError(Diagnostic("invalid_envelope")) from exc
    snap = parse_snapshot(batch.snapshot)
    contest = snap.contest
    require(
        set(batch.problems) == contest.problems
        and all(0 < len(t) <= 100 for t in batch.problems.values()),
        "invalid_catalog",
    )
    require(
        all(v.strip() and v.isprintable() for v in (batch.title, *batch.problems.values())),
        "invalid_catalog",
    )
    ids = [contest.id, *contest.problems, *contest.participants, *snap.attempts]
    require(all(re.fullmatch(r"[\w-]{1,64}", x) for x in ids), "unsupported_id")
    require(snap.epoch < 2**31, "invalid_epoch")
    observed = contest.clock.elapsed_us(instant(batch.observed))
    require(
        all(
            a.elapsed_us <= min(observed, batch.minutes * 60000000)
            for a in snap.attempts.values()
        ),
        "outside_window",
    )
    require(len({v.ref.source for v in snap.history}) == len(snap.history), "duplicate_event")
    return batch, snap


def ingest(db: psycopg.Connection, data: object) -> Snapshot:
    return persist(db, *normalize(data))


def persist(db: psycopg.Connection, batch: Export, s: Snapshot) -> Snapshot:
    c = s.contest.id
    digest = hashlib.sha256(batch.model_dump_json().encode()).hexdigest()
    meta = (batch.title, s.contest.clock.start, batch.minutes)
    with db.transaction(), db.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (c,))
        old = cur.execute(
            "SELECT digest FROM imports WHERE contest=%s AND epoch=%s", (c, s.epoch)
        ).fetchone()
        if old:
            require(old[0] == digest, "conflicting_import")
            return s
        prior = cur.execute(
            "SELECT title,starts,minutes FROM contests WHERE contest=%s", (c,)
        ).fetchone()
        if prior:
            require(
                prior == meta
                and dict(
                    cur.execute("SELECT problem,title FROM problems WHERE contest=%s", (c,))
                )
                == batch.problems,
                "catalog_changed",
            )
            require(
                {
                    p
                    for (p,) in cur.execute(
                        "SELECT participant FROM participants WHERE contest=%s", (c,)
                    )
                }
                == s.contest.participants,
                "registry_changed",
            )
            latest = cur.execute(
                "SELECT epoch, observed FROM imports WHERE contest=%s ORDER BY epoch DESC LIMIT 1",
                (c,),
            ).fetchone()
            require(
                bool(latest and latest[0] < s.epoch and latest[1] <= instant(batch.observed)),
                "stale_import",
            )
        else:
            cur.execute("INSERT INTO contests VALUES (%s,%s,%s,%s)", (c, *meta))
            cur.executemany(
                "INSERT INTO participants VALUES (%s,%s)",
                [(c, p) for p in sorted(s.contest.participants)],
            )
            cur.executemany(
                "INSERT INTO problems VALUES (%s,%s,%s)",
                [(c, p, t) for p, t in batch.problems.items()],
            )
        attempts = {(a.id, a.participant, a.problem, a.elapsed_us) for a in s.attempts.values()}
        revisions = {
            (v.ref.attempt, v.ref.revision, v.ref.source, v.verdict.value) for v in s.history
        }
        previous = set(
            cur.execute(
                "SELECT attempt,participant,problem,elapsed_us FROM attempts WHERE contest=%s",
                (c,),
            )
        )
        history = set(
            cur.execute(
                "SELECT attempt,revision,event,verdict FROM revisions WHERE contest=%s", (c,)
            )
        )
        require(previous <= attempts, "conflicting_attempt")
        require(history <= revisions, "conflicting_revision")
        cur.execute(
            "INSERT INTO imports(contest,epoch,source,digest,observed) VALUES (%s,%s,%s,%s,%s)",
            (c, s.epoch, batch.source, digest, instant(batch.observed)),
        )
        cur.executemany(
            "INSERT INTO attempts VALUES (%s,%s,%s,%s,%s,%s)",
            [(c, *row, s.epoch) for row in sorted(attempts - previous)],
        )
        cur.executemany(
            "INSERT INTO revisions VALUES (%s,%s,%s,%s,%s,%s)",
            [(c, *row, s.epoch) for row in sorted(revisions - history)],
        )
        cur.execute(
            "INSERT INTO snapshots VALUES (%s,%s,%s,%s)",
            (c, s.id, s.epoch, s.contest.policy.value),
        )
        cur.executemany(
            "INSERT INTO members VALUES (%s,%s,%s,%s)",
            [(c, s.id, sid, r.ref.revision) for sid, r in s.selected.items()],
        )
    return s


if __name__ == "__main__":
    import sys

    try:
        with psycopg.connect(dsn(), autocommit=True) as conn:
            print(ingest(conn, json.loads(Path(sys.argv[1]).read_text())).id)
    except ValidationError as error:
        sys.exit(json.dumps({"issues": [d.code for d in error.diagnostics]}))
    except (ValueError, IndexError, OSError, psycopg.Error) as error:
        sys.exit(json.dumps({"error": type(error).__name__}))
