"""The private write boundary. No demo result or scenario ID is a review reference."""

import json
from typing import Annotated, Literal

from fastapi import APIRouter, Header, Request, Response
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from apps.worker.queue import enqueue, notify

from .auth import authenticate, digest
from .monitor import Playback, Replay, Triage, control
from .routing import Route, review
from .schemas import Override
from .store import Record, Store, check, uid

router = APIRouter(prefix="/api/ops/{contest}")
TRANSITIONS = {
    "Open": ["Investigating", "Awaiting evidence", "Dismissed"],
    "Investigating": ["Awaiting evidence", "Resolved", "Dismissed"],
    "Awaiting evidence": ["Investigating", "Dismissed"],
    "Ready for review": ["Awaiting evidence", "Resolved", "Dismissed"],
    "Resolved": ["Reopened"],
    "Dismissed": ["Reopened"],
    "Reopened": ["Investigating", "Awaiting evidence", "Dismissed"],
}
type Text = Annotated[str, Field(min_length=8, max_length=3000)]
type Title = Annotated[str, Field(min_length=3, max_length=120)]
type Severity = Literal["High", "Medium", "Low"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Complaint(Input):
    action: Literal["complaint"]
    problem: str
    attempt: str | None = None
    subject: Title
    description: Text


class Create(Input):
    action: Literal["create"]
    title: Title
    severity: Severity
    problem: str


class Scoped(Input):
    case_id: str
    version: int


class Edit(Scoped):
    action: Literal["link", "unlink", "assign", "attach", "transition", "severity", "note"]
    value: str = Field(min_length=1, max_length=1500)
    rationale: str | None = Field(default=None, max_length=3000)


class Investigate(Scoped):
    action: Literal["investigate"]


class Propose(Scoped):
    action: Literal["propose"]
    evidence: str
    statement: int
    snapshot: str
    candidates: list[Override] = Field(max_length=5000)
    rationale: Text


class Trial(Scoped):
    action: Literal["simulate", "submit"]
    proposal: str


class Decide(Scoped):
    action: Literal["approve", "reject", "request_evidence"]
    proposal: str
    review: str
    expected_active: str | None
    rationale: Text


class Import(Input):
    action: Literal["import"]


class Retry(Input):
    action: Literal["retry"]
    job: str


class Publish(Input):
    action: Literal["update"]
    message: Text


type Command = Annotated[
    Complaint
    | Create
    | Edit
    | Investigate
    | Propose
    | Trial
    | Decide
    | Import
    | Retry
    | Replay
    | Playback
    | Triage
    | Route
    | Publish,
    Field(discriminator="action"),
]


class Receipt(BaseModel):
    id: str
    job: str | None = None
    status_url: str | None = None


def membership(s: Store, c: str, user: str) -> Record:
    row = s.find(
        """SELECT authority,participant FROM memberships JOIN accounts USING(login)
        WHERE contest=%s AND login=%s AND memberships.enabled AND accounts.enabled FOR SHARE""",
        c,
        user,
    )
    check(row)
    return row


def assigned(s: Store, c: str, user: str, p: str) -> bool:
    return bool(
        s.find(
            """SELECT login FROM assignments JOIN memberships USING(contest,login) JOIN accounts USING(login)
        WHERE contest=%s AND login=%s AND problem=%s AND authority='setter' AND memberships.enabled AND accounts.enabled FOR SHARE""",
            c,
            user,
            p,
        )
    )


def authorize(s: Store, c: str, user: str, m: Record, b: Command) -> Record:
    role = m["authority"]
    if isinstance(b, Complaint):
        check(role == "participant")
    elif isinstance(b, (Propose, Trial)):
        check(role == "setter")
    elif isinstance(b, Investigate) or (isinstance(b, Edit) and b.action == "note"):
        check(role in ("setter", "director"))
    else:
        check(role == "director")
    if isinstance(b, Scoped):
        case = s.one("SELECT * FROM cases WHERE contest=%s AND id=%s FOR UPDATE", c, b.case_id)
        if role == "setter":
            check(case["setter"] == user and assigned(s, c, user, case["problem"]))
        return case
    return {}


def fresh(ok: object, reason: str = "Case changed. Refresh before continuing.") -> None:
    check(ok, reason, 409)


def validate(
    s: Store,
    c: str,
    case: Record,
    evidence: str,
    lines: list[Record],
    snapshot: str,
    statement: int,
) -> Record:
    ev = s.one(
        "SELECT * FROM evidence_versions WHERE contest=%s AND id=%s AND case_id=%s",
        c,
        evidence,
        case["id"],
    )
    fresh(
        ev["version"] == case["version"] and ev["source"] == case["source"],
        "Evidence superseded. Prepare a new investigation.",
    )
    fresh(ev["snapshot"] == snapshot == s.current(c), "Snapshot superseded. Investigate again.")
    fresh(ev["statement"] == statement, "Statement version changed.")
    fresh(
        s.find(
            """SELECT 1 FROM incidents i JOIN statements st USING(contest,problem,version)
      JOIN traces USING(contest,incident) WHERE contest=%s AND incident=%s AND version=%s AND NOT ambiguous""",
            c,
            case["source"],
            statement,
        ),
        "Missing trace or ambiguous rule.",
    )
    fresh(
        not ev["report"]["blocked"]
        and s.find(
            """SELECT 1 FROM proposals WHERE contest=%s AND proposal='correction-1'
               AND incident=%s AND problem=%s AND snapshot=%s""",
            c,
            case["source"],
            case["problem"],
            snapshot,
        ),
        "No eligible synthetic evidence batch for this investigation.",
    )
    # Independently derive every affected member. Only the reviewed synthetic batch is trusted here.
    rows = s.all(
        """SELECT a.attempt,m.revision,r.event,k.verdict FROM members m JOIN attempts a USING(contest,attempt)
        JOIN revisions r USING(contest,attempt,revision)
        LEFT JOIN (SELECT * FROM candidates WHERE proposal='correction-1') k USING(contest,snapshot,attempt,revision)
        WHERE m.contest=%s AND m.snapshot=%s AND a.problem=%s ORDER BY a.attempt""",
        c,
        snapshot,
        case["problem"],
    )
    check(
        rows
        and all(r["verdict"] for r in rows)
        and len({r["attempt"] for r in rows}) == len(rows)
        and len(lines) == len(rows)
        and sorted(lines, key=lambda x: x["attempt"])
        == sorted(rows, key=lambda x: x["attempt"]),
        "Supply every matching synthetic fixture verdict and exact revision once.",
        422,
    )
    return ev


def verify(s: Store, c: str, case: Record, p: Record) -> None:
    fresh(
        p["author"] == case["setter"] and assigned(s, c, p["author"], case["problem"]),
        "Setter assignment changed.",
    )
    validate(s, c, case, p["evidence"], p["candidates"], p["snapshot"], p["statement"])


def proposal(s: Store, c: str, case: Record, key: str) -> Record:
    return s.one(
        """SELECT p.*,e.statement,e.snapshot FROM corrections p JOIN evidence_versions e
        ON (p.contest,p.evidence)=(e.contest,e.id) WHERE p.contest=%s AND p.case_id=%s AND p.id=%s""",
        c,
        case["id"],
        key,
    )


def edit_case(s: Store, c: str, case: Record, b: Edit) -> None:
    key = case["id"]
    v = b.value
    if b.action in ("link", "unlink"):
        check(
            s.find(
                "SELECT 1 FROM receipts WHERE contest=%s AND id=%s AND problem=%s",
                c,
                v,
                case["problem"],
            )
        )
        if b.action == "link":
            fresh(
                s.find(
                    "INSERT INTO groupings VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING receipt",
                    c,
                    key,
                    v,
                    case["problem"],
                ),
                "Already linked.",
            )
        else:
            fresh(
                s.find(
                    "DELETE FROM groupings WHERE contest=%s AND case_id=%s AND receipt=%s RETURNING receipt",
                    c,
                    key,
                    v,
                ),
                "Link missing.",
            )
    elif b.action == "assign":
        check(assigned(s, c, v, case["problem"]))
        s.execute("UPDATE cases SET setter=%s WHERE contest=%s AND id=%s", v, c, key)
    elif b.action == "attach":
        check(
            s.find(
                "SELECT 1 FROM incidents WHERE contest=%s AND incident=%s AND problem=%s",
                c,
                v,
                case["problem"],
            )
        )
        s.execute("UPDATE cases SET source=%s WHERE contest=%s AND id=%s", v, c, key)
    elif b.action == "severity":
        check(v in ("High", "Medium", "Low"), "Invalid severity.", 422)
        s.execute("UPDATE cases SET severity=%s WHERE contest=%s AND id=%s", v, c, key)
    elif b.action == "transition":
        fresh(v in TRANSITIONS[case["state"]], "Transition unavailable.")
        if v == "Reopened":
            check(
                b.rationale and len(b.rationale.strip()) >= 8,
                "Give a reopening rationale.",
                422,
            )
        s.execute("UPDATE cases SET state=%s WHERE contest=%s AND id=%s", v, c, key)
    if b.action not in ("note", "severity"):
        s.execute("UPDATE cases SET version=version+1 WHERE contest=%s AND id=%s", c, key)


def decide(s: Store, c: str, user: str, case: Record, p: Record, r: Record, b: Decide) -> None:
    check(
        sum(ch.isalnum() for ch in b.rationale) >= 5,
        "Please explain your decision in words.",
        422,
    )
    fresh(
        r["id"] == b.review and r["state"] == "Pending" and case["state"] == "Ready for review",
        "Review no longer pending.",
    )
    current = s.find(
        "SELECT review FROM active_reviews WHERE contest=%s AND problem=%s FOR UPDATE",
        c,
        p["problem"],
    ).get("review")
    fresh(current == b.expected_active, "Active reference changed. Reload the comparison.")
    if b.action == "request_evidence":
        outcome = "More evidence"
        s.execute(
            "UPDATE cases SET state='Awaiting evidence',version=version+1 WHERE contest=%s AND id=%s",
            c,
            case["id"],
        )
    else:
        verify(s, c, case, p)
        fresh(
            r["result"]
            and r["report"]
            and r["result"]["snapshot"] == p["snapshot"]
            and r["result"]["proposal"] == p["id"],
            "Calculation does not match reviewed evidence.",
        )
        outcome = "Approved" if b.action == "approve" else "Rejected"
        s.execute(
            "INSERT INTO decisions(contest,review,director,outcome,previous,rationale) VALUES(%s,%s,%s,%s,%s,%s)",
            c,
            r["id"],
            user,
            outcome,
            current,
            b.rationale,
        )
        if outcome == "Approved":
            s.execute(
                """INSERT INTO active_reviews VALUES(%s,%s,%s) ON CONFLICT(contest,problem)
                DO UPDATE SET review=excluded.review""",
                c,
                p["problem"],
                r["id"],
            )
    s.execute("UPDATE reviews SET state=%s WHERE contest=%s AND id=%s", outcome, c, r["id"])
    notify(s, c, user, p["author"], outcome + " · " + case["title"], case["id"])


def encode(value: object) -> str:
    return json.dumps(value, default=str)


def perform(
    s: Store, c: str, u: str, m: Record, case: Record, b: Command, correlation: str
) -> Receipt:
    key = uid()
    job = None
    before = dict(case)
    snapshot = s.current(c)
    details: Record = {}
    if isinstance(b, Scoped):
        fresh(case["version"] == b.version)
        key = case["id"]
    if isinstance(b, Complaint):
        check(s.find("SELECT 1 FROM problems WHERE contest=%s AND problem=%s", c, b.problem))
        if b.attempt is not None:
            check(
                s.find(
                    """SELECT 1 FROM members JOIN attempts USING(contest,attempt)
                WHERE contest=%s AND snapshot=%s AND participant=%s AND problem=%s AND attempt=%s""",
                    c,
                    snapshot,
                    m["participant"],
                    b.problem,
                    b.attempt,
                )
            )
        s.execute(
            "INSERT INTO receipts(contest,id,owner,problem,attempt,subject,description) VALUES(%s,%s,%s,%s,%s,%s,%s)",
            c,
            key,
            u,
            b.problem,
            b.attempt,
            b.subject,
            b.description,
        )
        enqueue(s, c, u, "complaint", key)
    elif isinstance(b, Route):
        key = b.receipt
        job = review(s, c, u, b, details)
    elif isinstance(b, (Replay, Playback, Triage)):
        key, job, case = control(s, c, u, key, b, details)
    elif isinstance(b, Create):
        check(s.find("SELECT 1 FROM problems WHERE contest=%s AND problem=%s", c, b.problem))
        case = s.one(
            "INSERT INTO cases(contest,id,problem,title,severity) VALUES(%s,%s,%s,%s,%s) RETURNING *",
            c,
            key,
            b.problem,
            b.title,
            b.severity,
        )
    elif isinstance(b, Edit):
        edit_case(s, c, case, b)
        details["value"] = b.value
    elif isinstance(b, Publish):
        s.execute(
            "INSERT INTO bulletins(contest,id,message) VALUES(%s,%s,%s)", c, key, b.message
        )
    elif isinstance(b, Import):
        job = enqueue(s, c, u, "import", key, snapshot=snapshot)
    elif isinstance(b, Retry):
        key = b.job
        fresh(
            s.find(
                """UPDATE jobs SET state='Ready',budget=budget+1,finished=NULL,scheduled=now()
            WHERE contest=%s AND id=%s AND state='Failed' RETURNING id""",
                c,
                key,
            ),
            "Only exhausted transient failures can be retried.",
        )
        job = key
    elif isinstance(b, Investigate):
        fresh(
            case["source"] and case["state"] == "Investigating",
            "Attach evidence and start investigating first.",
        )
        key = uid()
        job = enqueue(s, c, u, "investigation", key, case, snapshot)
    elif isinstance(b, Propose):
        fresh(case["state"] == "Investigating")
        lines = [x.model_dump() for x in b.candidates]
        validate(s, c, case, b.evidence, lines, b.snapshot, b.statement)
        key = uid()
        s.execute(
            """INSERT INTO corrections(contest,id,case_id,problem,author,evidence,rationale,candidates)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            c,
            key,
            b.case_id,
            case["problem"],
            u,
            b.evidence,
            b.rationale,
            Jsonb(lines),
        )
        details["evidence"] = b.evidence
    elif isinstance(b, (Trial, Decide)):
        p = proposal(s, c, case, b.proposal)
        details.update(proposal=p["id"], evidence=p["evidence"], statement=p["statement"])
        if isinstance(b, Trial):
            check(p["author"] == u)
            fresh(case["state"] == "Investigating")
            verify(s, c, case, p)
        if b.action == "simulate":
            key = uid()
            fresh(
                s.find(
                    """INSERT INTO reviews(contest,id,proposal,problem) VALUES(%s,%s,%s,%s)
                ON CONFLICT DO NOTHING RETURNING id""",
                    c,
                    key,
                    p["id"],
                    case["problem"],
                ),
                "Simulation already requested.",
            )
            job = enqueue(s, c, u, "simulation", key, case, snapshot)
        else:
            r = s.one(
                "SELECT * FROM reviews WHERE contest=%s AND proposal=%s FOR UPDATE", c, p["id"]
            )
            key = r["id"]
            details["previous_review"] = r["state"]
            if isinstance(b, Decide):
                decide(s, c, u, case, p, r, b)
                details["expected_active"] = b.expected_active
            else:
                fresh(
                    r["state"] == "Calculated",
                    "Complete the simulation and impact report first.",
                )
                s.execute(
                    "UPDATE reviews SET state='Pending' WHERE contest=%s AND id=%s", c, key
                )
                s.execute(
                    "UPDATE cases SET state='Ready for review' WHERE contest=%s AND id=%s",
                    c,
                    b.case_id,
                )
            details["review"] = s.one(
                "SELECT state FROM reviews WHERE contest=%s AND id=%s", c, key
            )["state"]
    if case:
        details["case"] = s.one("SELECT * FROM cases WHERE contest=%s AND id=%s", c, case["id"])
    if job:
        details["job"] = job
    s.execute(
        """INSERT INTO audit(contest,actor,action,resource,case_id,before_state,after_state,correlation,snapshot,rationale)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        c,
        u,
        b.action,
        key,
        case.get("id"),
        Jsonb(before, dumps=encode),
        Jsonb(details, dumps=encode),
        correlation,
        snapshot,
        getattr(b, "rationale", None),
    )
    return Receipt(id=key, job=job, status_url=f"/api/ops/{c}/jobs/{job}" if job else None)


@router.post("/commands", status_code=201, responses={202: {"model": Receipt}})
def command(
    request: Request,
    response: Response,
    contest: str,
    body: Command,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> Receipt:
    fingerprint = digest(json.dumps(body.model_dump(), sort_keys=True, separators=(",", ":")))
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        s.lock(contest)
        user = authenticate(s, request)["login"]
        m = membership(s, contest, user)
        case = authorize(s, contest, user, m, body)
        scope = (contest, user, body.action, idempotency_key)
        old = s.find(
            "SELECT * FROM requests WHERE contest=%s AND actor=%s AND operation=%s AND key=%s",
            *scope,
        )
        if old:
            fresh(
                old["fingerprint"] == fingerprint,
                "Request key already used with different input.",
            )
            result = Receipt.model_validate(old["receipt"])
        else:
            result = perform(s, contest, user, m, case, body, request.state.id)
            s.execute(
                "INSERT INTO requests(contest,actor,operation,key,fingerprint,receipt) VALUES(%s,%s,%s,%s,%s,%s)",
                *scope,
                fingerprint,
                Jsonb(result.model_dump()),
            )
    response.status_code = 202 if result.job else 201
    return result
