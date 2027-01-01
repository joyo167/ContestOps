"""Authenticated as-of reads and director commands for synthetic replay only."""

from dataclasses import asdict, dataclass
from typing import Literal

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from apps.worker.queue import enqueue
from integrations.simulator.tape import Event as Source
from intelligence.windows import WIDTH, summarize

from .auth import authenticate
from .store import Record, Store, check

router = APIRouter(prefix="/api/ops/{contest}")


@dataclass(frozen=True, slots=True)
class Observation(Source):
    """Public replay fields. No evaluation metadata."""


class MonitorInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Replay(MonitorInput):
    action: Literal["replay"]
    seed: int = Field(default=41, ge=0, le=999999)
    population: Literal[40, 100, 1000] = 1000
    previous: str | None = None


class Playback(MonitorInput):
    action: Literal["play", "pause", "step", "speed", "advance"]
    run: str
    speed: Literal[1, 5, 10, 30, 60] = 30
    seconds: int = Field(default=120, ge=1, le=3750)


class Triage(MonitorInput):
    action: Literal["acknowledge", "dismiss_alert", "link_alert", "open_case"]
    run: str
    alert: str
    revision: int
    target: str | None = None
    rationale: str | None = Field(default=None, min_length=8, max_length=1000)


def latest(s: Store, c: str) -> Record:
    return s.find(
        """SELECT *,least(horizon,elapsed+CASE WHEN running THEN greatest(0,extract(epoch FROM clock_timestamp()-origin))*speed ELSE 0 END) AS clock
 FROM replay_runs WHERE contest=%s ORDER BY created DESC,id DESC LIMIT 1""",
        c,
    )


def watermark(row: Record) -> float:
    # A single step may expose just one of multiple deliveries at an exact deadline.
    return float(row["clock"]) - (0.000001 if row["step_no"] else 0)


def control(
    s: Store, c: str, u: str, key: str, b: Replay | Playback | Triage, details: Record
) -> tuple[str, str | None, Record]:
    row = latest(s, c)
    run = row.get("id")
    details["run"] = run
    if isinstance(b, Replay):
        check(run == b.previous, "The replay has changed.", 409)
        s.execute(
            "INSERT INTO replay_runs(id,contest,seed,population) VALUES(%s,%s,%s,%s)",
            key,
            c,
            b.seed,
            b.population,
        )
        details["run"] = key
        return key, enqueue(s, c, u, "replay", key), {}
    check(run == b.run and row["ready"], "Replay unavailable.", 409)
    at = row["clock"]
    if isinstance(b, Playback):
        running = row["running"]
        speed = row["speed"]
        step = row["step_no"]
        if b.action == "speed":
            speed = b.speed
        elif b.action == "play":
            running = True
            step = None
        elif b.action == "pause":
            running = False
        elif b.action == "advance":
            at = min(at + b.seconds, row["horizon"])
            running = False
            step = None
        else:
            nxt = s.find(
                "SELECT seq,arrived FROM observations WHERE run=%s AND (arrived,seq)>(%s,%s) ORDER BY arrived,seq LIMIT 1",
                run,
                at,
                step or 2147483647,
            )
            running = False
            at = nxt.get("arrived", row["horizon"])
            step = nxt.get("seq")
        s.execute(
            "UPDATE replay_runs SET origin=clock_timestamp(),running=%s,speed=%s,elapsed=%s,step_no=%s WHERE id=%s",
            running,
            speed,
            at,
            step,
            run,
        )
        details.update(clock=at, speed=speed)
        return b.run, None, {}
    a = s.one(
        """SELECT a.*,r.revision,r.state FROM statistical_alerts a JOIN alert_revisions r USING(run,alert)
 WHERE run=%s AND alert=%s AND available<=%s ORDER BY revision DESC LIMIT 1 FOR UPDATE""",
        run,
        b.alert,
        watermark(row),
    )
    check(
        a["revision"] == b.revision and not a["dismissal"] and a["state"] != "Withdrawn",
        "Alert changed. Refresh evidence.",
        409,
    )
    details.update(alert=b.alert, revision=b.revision, clock=at)
    case: Record = {}
    if b.action == "acknowledge":
        check(not a["acknowledged"], "Already acknowledged.", 409)
        s.execute(
            "UPDATE statistical_alerts SET acknowledged=true WHERE run=%s AND alert=%s",
            run,
            b.alert,
        )
    elif b.action == "dismiss_alert":
        check(
            b.rationale and sum(ch.isalnum() for ch in b.rationale) >= 6,
            "Explain the dismissal.",
            422,
        )
        s.execute(
            "UPDATE statistical_alerts SET dismissal=%s WHERE run=%s AND alert=%s",
            b.rationale,
            run,
            b.alert,
        )
    else:
        check(
            not s.find("SELECT 1 FROM alert_links WHERE run=%s AND alert=%s", run, b.alert),
            "Already linked.",
            409,
        )
        p = a["problem"]
        if b.action == "open_case":
            check(
                s.find("SELECT 1 FROM problems WHERE contest=%s AND problem=%s", c, p),
                "No matching contest problem.",
                422,
            )
            case = s.one(
                "INSERT INTO cases(contest,id,problem,title,severity) VALUES(%s,%s,%s,%s,'Medium') RETURNING *",
                c,
                key,
                p,
                f"Synthetic signal · {p} · {a['detector']} · {b.run[:6]}",
            )
        else:
            case = s.one(
                "SELECT * FROM cases WHERE contest=%s AND problem=%s AND id=%s FOR UPDATE",
                c,
                p,
                b.target,
            )
        s.execute(
            "INSERT INTO alert_links VALUES(%s,%s,%s,%s,%s)", c, run, b.alert, p, case["id"]
        )
    return case.get("id", b.alert), None, case


class MonitorWindow(BaseModel):
    problem: str
    start: int
    available: float
    total: int
    settled: int
    wa: int
    pending: int
    reports: int
    reporters: int
    people: int
    latency: float | None
    p95: float | None
    queue: float | None
    wrong: float | None
    baseline: float | None
    history: int
    peers: int
    version: int
    final: bool


class Reading(MonitorWindow):
    duplicates: int


class SignalSummary(BaseModel):
    key: str
    detector: str
    algorithm: str
    problem: str
    start: int
    end: int
    available: float
    observed: float
    baseline: float
    threshold: float
    n: int
    history: int
    completeness: float
    state: str
    version: int
    severity: str
    explanation: str
    first: float | None
    scope: str


class Contributor(SignalSummary):
    trigger: list[Reading]
    transition: list[Reading]
    corrections: list[Reading]
    comparison: list[MonitorWindow]


class Alert(SignalSummary):
    contributors: list[Contributor] = []
    case_problem: str
    acknowledged: bool
    dismissal: str | None
    case_id: str | None


class Monitor(BaseModel):
    run: str | None = None
    status: str = "Empty"
    clock: float = 0
    last: float | None = None
    speed: int = 30
    seed: int = 41
    population: int = 1000
    windows: list[MonitorWindow] = []
    alerts: list[Alert] = []
    delivered: int = 0


def verify(s: Store, c: str, r: Request) -> Record:
    actor = authenticate(s, r)["login"]
    check(
        s.find(
            "SELECT 1 FROM memberships WHERE contest=%s AND login=%s AND enabled AND authority IN ('director','reviewer') FOR SHARE",
            c,
            actor,
        )
    )
    return latest(s, c)


def projection(s: Store, row: Record) -> Monitor:
    if not row:
        return Monitor()
    run = row["id"]
    result = Monitor(
        run=run,
        status="Preparing",
        speed=row["speed"],
        seed=row["seed"],
        population=row["population"],
    )
    if not row["ready"]:
        job = s.find("SELECT state FROM jobs WHERE kind='replay' AND resource=%s", run)
        if job.get("state") in ("Failed", "Quarantined", "Superseded"):
            result.status = job["state"]
        return result
    at = result.clock = row["clock"]
    limit = row["step_no"] or 2147483647
    result.status = (
        "Finished" if at >= row["horizon"] else "Playing" if row["running"] else "Paused"
    )
    last = s.find(
        "SELECT arrived,seq FROM observations WHERE run=%s AND (arrived,seq)<=(%s,%s) ORDER BY arrived DESC,seq DESC LIMIT 1",
        run,
        at,
        limit,
    )
    result.last = last.get("arrived")
    result.delivered = last.get("seq", 0)
    boundary = watermark(row)
    result.windows = [
        MonitorWindow.model_validate(r["metrics"])
        for r in s.all(
            """SELECT DISTINCT ON (bucket,problem) metrics FROM feature_windows WHERE run=%s AND available<=%s ORDER BY bucket,problem,revision DESC""",
            run,
            boundary,
        )
    ]
    cutoff = max(0, int((boundary - 30) // WIDTH) * WIDTH)
    live: dict[tuple[int, str], list[Source]] = {}
    for r in s.all(
        "SELECT payload FROM observations WHERE run=%s AND submitted>=%s AND seq<=%s ORDER BY seq",
        run,
        cutoff,
        result.delivered,
    ):
        e = Source(**r["payload"])
        live.setdefault((int(e.submitted // WIDTH) * WIDTH, e.problem), []).append(e)
    for (start, p), events in sorted(live.items()):
        w = summarize(events[0].contest, p, start, at, events, False)
        result.windows.append(MonitorWindow.model_validate(asdict(w) | w.metrics()))
    for r in s.all(
        """SELECT evidence,statistical_alerts.problem AS case_problem,acknowledged,dismissal,l.case_id FROM alert_revisions
 JOIN statistical_alerts USING(run,alert) LEFT JOIN alert_links l USING(run,alert)
 WHERE run=%s AND available<=%s ORDER BY available,alert,revision""",
        run,
        boundary,
    ):
        result.alerts.append(Alert.model_validate(r.pop("evidence") | r))
    return result


@router.get("/monitor")
def monitor(request: Request, contest: str) -> Monitor:
    with request.app.state.pool.connection() as db, db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        s = Store(db)
        return projection(s, verify(s, contest, request))


@router.get("/observations")
def observations(
    request: Request,
    contest: str,
    run: str,
    problem: str,
    bucket: int,
    alert: str | None = None,
    revision: int = 1,
    contributor: str | None = None,
    part: Literal["trigger", "transition", "corrections"] | None = None,
    offset: int = Query(0, ge=0),
) -> list[Observation]:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        row = verify(s, contest, request)
        check(row and row["id"] == run and row["ready"], "Replay changed.", 409)
        at = row["clock"]
        limit = row["step_no"] or 2147483647
        check(
            not (part or contributor) or (alert and part and contributor),
            "Incomplete evidence selection.",
            422,
        )
        if alert:
            item = s.one(
                """SELECT refs,available,evidence FROM alert_evidence JOIN alert_revisions USING(run,alert,revision)
        WHERE run=%s AND alert=%s AND revision=%s AND available<=%s""",
                run,
                alert,
                revision,
                watermark(row),
            )
            refs = item["refs"]
            cutoff = item["available"]
            if part:
                reading = next(
                    (
                        w
                        for member in item["evidence"].get("contributors", [])
                        if member["key"] == contributor and member["problem"] == problem
                        for w in member[part]
                        if w["start"] == bucket and w["available"] <= cutoff
                    ),
                    None,
                )
                if reading is None:
                    check(False, "Observation unavailable.", 404)
                    return []
                refs = reading["refs"]
                cutoff = reading["available"]
            rows = s.all(
                "SELECT payload FROM observations WHERE run=%s AND event_id=ANY(%s) AND arrived<=%s AND seq<=%s ORDER BY seq LIMIT 51 OFFSET %s",
                run,
                refs,
                cutoff,
                limit,
                offset,
            )
        else:
            rows = s.all(
                "SELECT payload FROM observations WHERE run=%s AND problem=%s AND submitted>=%s AND submitted<%s AND arrived<=%s AND seq<=%s ORDER BY seq LIMIT 51 OFFSET %s",
                run,
                problem,
                bucket,
                bucket + WIDTH,
                at,
                limit,
                offset,
            )
        return [Observation(**r["payload"]) for r in rows]
