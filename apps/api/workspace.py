"""Allowlisted private projections. No credentials, ownership tokens or raw job payloads."""

from datetime import datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from . import schemas as m
from .auth import authenticate
from .commands import TRANSITIONS, membership
from .store import Record, Store, check

router = APIRouter(prefix="/api/ops/{contest}")


class Report(BaseModel):
    id: str
    problem: str
    subject: str
    description: str
    attempt: str | None
    created: datetime
    links: list[str] = []
    processed: bool | None = None


class Case(BaseModel):
    id: str
    title: str
    version: int
    severity: str
    problem: str
    state: str
    setter: str | None
    source: str | None


class EvidenceFile(BaseModel):
    id: str
    case_id: str
    version: int
    snapshot: str
    statement: int
    rule: str
    attempts: list[m.Submission]
    trace: m.Trace | None
    candidates: list[m.Override]
    blocked: str | None


class ProposalView(BaseModel):
    id: str
    author: str
    case_id: str
    evidence: str
    rationale: str
    review: str | None
    state: str | None
    result: m.Result | None
    active: str | None
    decision: str | None
    report: dict[str, int] | None


class Event(BaseModel):
    seq: int
    created: datetime
    action: str
    actor: str
    resource: str
    case_id: str | None
    before_state: Record | None
    after_state: Record
    rationale: str | None
    snapshot: str | None
    correlation: str


class Job(BaseModel):
    id: str
    kind: str
    state: str
    status: str
    resource: str
    case_id: str | None
    attempts: int
    budget: int
    created: datetime
    scheduled: datetime
    failure: str | None
    duration: float | None


class Health(BaseModel):
    workers: list[datetime]
    backlog: int
    jobs: list[Job]
    oldest: float | None


class Note(BaseModel):
    created: datetime
    message: str


class Source(BaseModel):
    incident: str
    problem: str
    title: str
    version: int


class Workspace(BaseModel):
    login: str
    authority: str
    snapshot: str
    problems: list[str]
    updates: list[Note]
    inbox: list[Note]
    reports: list[Report] = []
    attempts: list[m.Submission] = []
    setters: dict[str, list[str]] = {}
    sources: list[Source] = []
    cases: list[Case] = []
    transitions: dict[str, list[str]] = {}
    files: list[EvidenceFile] = []
    proposals: list[ProposalView] = []
    history: list[Event] = []
    jobs: list[Job] = []
    health: Health | None = None


JOBS = """SELECT j.*,CASE state WHEN 'Ready' THEN 'Queued' WHEN 'Leased' THEN 'Running'
 WHEN 'Retry waiting' THEN 'Retry scheduled' ELSE state END status,
 extract(epoch FROM a.ended-a.started)*1000 duration FROM jobs j
 LEFT JOIN job_attempts a ON (a.contest,a.job,a.attempt)=(j.contest,j.id,j.attempts)
 WHERE j.contest=%s"""


def allowed_cases(s: Store, c: str, u: str, role: str) -> list[Record]:
    return s.all(
        """SELECT k.* FROM cases k WHERE contest=%s AND (%s OR (setter=%s AND EXISTS(
      SELECT 1 FROM assignments a WHERE a.contest=k.contest AND a.login=k.setter AND a.problem=k.problem)))
      ORDER BY created DESC""",
        c,
        role in ("director", "reviewer"),
        u,
    )


@router.get("/jobs/{job}")
def status(request: Request, contest: str, job: str) -> Job:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        user = authenticate(s, request)["login"]
        role = membership(s, contest, user)["authority"]
        check(role in ("director", "reviewer", "setter"))
        row = s.one(JOBS + " AND j.id=%s", contest, job)
        check(
            role == "director"
            or row["case_id"] in [x["id"] for x in allowed_cases(s, contest, user, role)]
        )
        return Job(**row)


@router.get("/receipts/{receipt}")
def receipt(request: Request, contest: str, receipt: str) -> Report:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        user = authenticate(s, request)["login"]
        check(membership(s, contest, user)["authority"] == "participant")
        return Report(
            **s.one(
                "SELECT * FROM receipts WHERE contest=%s AND owner=%s AND id=%s",
                contest,
                user,
                receipt,
            )
        )


@router.get("/workspace")
def workspace(request: Request, contest: str) -> Workspace:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        s.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        c = contest
        u = authenticate(s, request)["login"]
        member = membership(s, c, u)
        role = member["authority"]
        snapshot = s.current(c)
        data = Workspace(
            login=u,
            authority=role,
            snapshot=snapshot,
            problems=[
                p["problem"]
                for p in s.all(
                    """SELECT problem FROM problems WHERE contest=%s
            AND (%s OR problem IN (SELECT problem FROM assignments WHERE contest=%s AND login=%s)) ORDER BY problem""",
                    c,
                    role != "setter",
                    c,
                    u,
                )
            ],
            updates=[
                Note(**x)
                for x in s.all(
                    "SELECT * FROM bulletins WHERE contest=%s ORDER BY created DESC", c
                )
            ],
            inbox=[
                Note(**x)
                for x in s.all(
                    """SELECT message,delivered created FROM inbox JOIN outbox USING(contest,event)
              WHERE contest=%s AND recipient=%s AND (
              (%s='participant' AND case_id IS NULL AND EXISTS(SELECT 1 FROM jobs j
                WHERE j.contest=outbox.contest AND j.id=outbox.job AND j.actor=outbox.recipient)) OR
              (%s='setter' AND EXISTS(SELECT 1 FROM cases k JOIN assignments a ON
                (a.contest,a.login,a.problem)=(k.contest,k.setter,k.problem)
                WHERE k.contest=outbox.contest AND k.id=outbox.case_id AND k.setter=outbox.recipient)))
              ORDER BY delivered DESC""",
                    c,
                    u,
                    role,
                    role,
                )
            ],
        )
        if role == "participant":
            data.reports = [
                Report(**x)
                for x in s.all(
                    "SELECT * FROM receipts WHERE contest=%s AND owner=%s ORDER BY created DESC",
                    c,
                    u,
                )
            ]
            data.attempts = [
                m.Submission(**x)
                for x in s.all(
                    """SELECT * FROM members JOIN attempts USING(contest,attempt)
                JOIN revisions USING(contest,attempt,revision) WHERE contest=%s AND snapshot=%s AND participant=%s ORDER BY elapsed_us""",
                    c,
                    snapshot,
                    member["participant"],
                )
            ]
            return data
        check(role in ("setter", "reviewer", "director"))
        data.cases = [Case(**x) for x in allowed_cases(s, c, u, role)]
        ids = [x.id for x in data.cases]
        data.files = [
            EvidenceFile(
                **x["report"],
                id=x["id"],
                case_id=x["case_id"],
                snapshot=x["snapshot"],
                version=x["version"],
            )
            for x in s.all(
                """SELECT * FROM evidence_versions
            WHERE contest=%s AND case_id=ANY(%s) ORDER BY version DESC,id""",
                c,
                ids,
            )
        ]
        data.proposals = [
            ProposalView(**x)
            for x in s.all(
                """SELECT p.*,r.state,r.result,r.report,r.id review,a.review active,d.rationale decision FROM corrections p
            LEFT JOIN reviews r ON (p.contest,p.id)=(r.contest,r.proposal)
            LEFT JOIN active_reviews a ON (a.contest,a.problem)=(p.contest,p.problem)
            LEFT JOIN decisions d ON (d.contest,d.review)=(r.contest,r.id)
            WHERE p.contest=%s AND p.case_id=ANY(%s) ORDER BY p.created DESC""",
                c,
                ids,
            )
        ]
        data.history = [
            Event(**x)
            for x in s.all(
                "SELECT * FROM audit WHERE contest=%s AND (%s OR case_id=ANY(%s)) ORDER BY seq DESC",
                c,
                role != "setter",
                ids,
            )
        ]
        data.jobs = [
            Job(**x)
            for x in s.all(JOBS + " AND j.case_id=ANY(%s) ORDER BY j.created DESC", c, ids)
        ]
        if role == "director":
            data.transitions = TRANSITIONS
            data.sources = [
                Source(**x)
                for x in s.all("SELECT * FROM incidents WHERE contest=%s ORDER BY incident", c)
            ]
            for r in s.all(
                """SELECT login,problem FROM assignments JOIN memberships USING(contest,login) JOIN accounts USING(login)
              WHERE contest=%s AND memberships.enabled AND accounts.enabled AND authority='setter'""",
                c,
            ):
                data.setters.setdefault(r["problem"], []).append(r["login"])
            data.reports = [
                Report(**x)
                for x in s.all(
                    """SELECT r.*,ARRAY(SELECT case_id FROM groupings g WHERE g.contest=r.contest AND g.receipt=r.id) links,
                EXISTS(SELECT 1 FROM jobs WHERE contest=r.contest AND resource=r.id AND kind IN ('complaint','classify') AND state='Completed') processed
                FROM receipts r WHERE contest=%s ORDER BY r.created DESC""",
                    c,
                )
            ]
            data.health = Health(
                workers=[
                    x["heartbeat"]
                    for x in s.all(
                        "SELECT heartbeat FROM workers WHERE heartbeat>now()-interval '60 seconds'"
                    )
                ],
                backlog=s.one(
                    "SELECT count(*) n FROM outbox LEFT JOIN inbox USING(contest,event) WHERE contest=%s AND delivered IS NULL",
                    c,
                )["n"],
                jobs=[Job(**x) for x in s.all(JOBS + " ORDER BY j.created DESC", c)],
                oldest=s.one(
                    "SELECT extract(epoch FROM now()-min(created)) age FROM jobs WHERE contest=%s AND state IN ('Ready','Retry waiting')",
                    c,
                )["age"],
            )
        return data
