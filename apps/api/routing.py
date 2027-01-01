"""Director-only advisory routing. Neither inference nor a route mutates an incident."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from apps.worker.queue import enqueue
from intelligence.inference.routing import LABELS, infer, registry

from .auth import authenticate, digest
from .store import Record, Store, check

router = APIRouter(prefix="/api/ops/{contest}/routing")
type Topic = Literal["Access", "Execution", "Other", "Standings", "Statement", "Verdict"]


class Route(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal[
        "assign_route", "correct_route", "defer_route", "accept_route", "reclassify"
    ]
    receipt: str
    revision: int = Field(ge=0)
    category: Topic | None = None


class Alternative(BaseModel):
    category: Topic
    score: float


class Feature(BaseModel):
    term: str
    contribution: float


class Prediction(BaseModel):
    category: Topic | None
    score: float | None
    status: str
    kind: str
    model: str | None
    version: str | None
    features: list[Feature]
    alternatives: list[Alternative]
    manual: bool
    ms: float


class Entry(BaseModel):
    receipt: str
    revision: int
    created: datetime
    action: str
    actor: str | None
    category: Topic | None
    prediction: Prediction | None
    fingerprint: str | None


class Routing(BaseModel):
    history: list[Entry]
    total: int
    pending: int
    failures: int
    corrections: int
    awaiting: int
    low: int
    topics: dict[str, int]
    problems: dict[str, int]
    trend: dict[str, int]
    labels: list[str]


class TrialText(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=3000)
    model: str | None = None


class Operating(BaseModel):
    coverage: float
    count: int
    manual: float
    accuracy: float | None
    incorrect: float | None
    high_errors: int
    abstention: dict[str, float]


class Performance(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1: float
    weighted: float
    matrix: list[list[int]]
    classes: dict[str, dict[str, float]]
    operating: Operating


class ModelHealth(BaseModel):
    available: bool
    version: str
    dataset: str | None
    selected: str | None
    threshold: float | None
    labels: list[str]
    results: dict[str, dict[str, Performance]]


def director(s: Store, c: str, request: Request) -> None:
    login = authenticate(s, request)["login"]
    check(
        s.find(
            "SELECT 1 FROM memberships WHERE contest=%s AND login=%s AND enabled AND authority='director' FOR SHARE",
            c,
            login,
        )
    )


def text_of(r: Record) -> str:
    return str(r["subject"]) + "\n" + str(r["description"])


def latest(s: Store, c: str, key: str) -> int:
    return int(
        s.one(
            "SELECT coalesce(max(revision),0) AS n FROM routing_events WHERE contest=%s AND receipt=%s",
            c,
            key,
        )["n"]
    )


def record(s: Store, j: Record, out: Record) -> None:
    c, key = j["contest"], j["resource"]
    item = s.one("SELECT * FROM receipts WHERE contest=%s AND id=%s FOR UPDATE", c, key)
    check(digest(text_of(item)) == out["fingerprint"], "Receipt changed.", 409)
    s.execute(
        """INSERT INTO routing_events(contest,receipt,revision,action,job,fingerprint,prediction)
    VALUES(%s,%s,%s,'prediction',%s,%s,%s) ON CONFLICT(contest,job) DO NOTHING""",
        c,
        key,
        latest(s, c, key) + 1,
        j["id"],
        out["fingerprint"],
        Jsonb(out["prediction"]),
    )


def review(s: Store, c: str, u: str, b: Route, details: Record) -> str | None:
    key = b.receipt
    item = s.one("SELECT * FROM receipts WHERE contest=%s AND id=%s FOR UPDATE", c, key)
    check(latest(s, c, key) == b.revision, "Routing changed. Refresh before continuing.", 409)
    details["revision"] = b.revision
    category = b.category
    check(
        (category is not None) == (b.action in ("correct_route", "assign_route")),
        "Select the appropriate category.",
        422,
    )
    if b.action == "reclassify":
        check(
            not s.find(
                """SELECT 1 FROM jobs WHERE contest=%s AND resource=%s AND kind IN ('classify','complaint')
                    AND state IN ('Ready','Leased','Retry waiting')""",
                c,
                key,
            ),
            "Already queued.",
            409,
        )
        return enqueue(s, c, u, "classify", key)
    if b.action in ("accept_route", "correct_route"):
        prior = s.one(
            """SELECT prediction,fingerprint FROM routing_events WHERE contest=%s AND receipt=%s
                  AND action='prediction' ORDER BY revision DESC LIMIT 1""",
            c,
            key,
        )
        p = Prediction.model_validate(prior["prediction"])
        check(
            p.category and prior["fingerprint"] == digest(text_of(item)),
            "No current suggestion.",
            409,
        )
        if b.action == "accept_route":
            active, _ = registry()
            check(
                not p.manual and p.version == active,
                "Manual review or reclassification required.",
                409,
            )
            category = p.category
        else:
            check(category != p.category, "Choose a different category.", 422)
    details["category"] = category
    s.execute(
        """INSERT INTO routing_events(contest,receipt,revision,action,actor,category)
     VALUES(%s,%s,%s,%s,%s,%s)""",
        c,
        key,
        b.revision + 1,
        b.action,
        u,
        category,
    )
    return None


@router.get("")
def overview(request: Request, contest: str) -> Routing:
    with request.app.state.pool.connection() as db, db.transaction():
        s = Store(db)
        s.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        director(s, contest, request)
        entries = [
            Entry(**x)
            for x in s.all(
                "SELECT * FROM routing_events WHERE contest=%s ORDER BY receipt,revision",
                contest,
            )
        ]
        human = {x.receipt: x.category for x in entries if x.actor}
        preds = {x.receipt: x.prediction for x in entries if x.prediction}
        items = s.all(
            "SELECT id,problem,to_char(created AT TIME ZONE 'UTC','YYYY-MM-DD HH24:00') bucket FROM receipts WHERE contest=%s ORDER BY created",
            contest,
        )
        problems: dict[str, int] = {}
        topics: dict[str, int] = {}
        trend: dict[str, int] = {}
        for r in items:
            key = r["id"]
            p = preds.get(key)
            label = human.get(key, p.category if p and not p.manual else None) or "Unassigned"
            for counts, k in ((problems, r["problem"]), (topics, label), (trend, r["bucket"])):
                counts[k] = counts.get(k, 0) + 1
        jobs = s.all(
            """SELECT DISTINCT ON(resource) resource,state FROM jobs WHERE contest=%s AND kind IN ('complaint','classify')
                ORDER BY resource,created DESC,id DESC""",
            contest,
        )
        return Routing(
            total=len(items),
            history=entries,
            topics=topics,
            problems=problems,
            trend=trend,
            labels=list(LABELS),
            pending=sum(j["state"] in ("Ready", "Leased", "Retry waiting") for j in jobs),
            failures=sum(
                j["state"] in ("Failed", "Quarantined")
                or (j["resource"] in preds and preds[j["resource"]].status == "Unavailable")
                for j in jobs
            ),
            corrections=sum(e.action == "correct_route" for e in entries),
            awaiting=sum(not human.get(r["id"]) for r in items),
            low=sum(p.manual and p.score is not None for p in preds.values()),
        )


@router.get("/model")
def model_health(request: Request, contest: str) -> ModelHealth:
    with request.app.state.pool.connection() as db, db.transaction():
        director(Store(db), contest, request)
        version, b = registry()
        return ModelHealth(
            available=bool(b),
            version=version,
            labels=list(LABELS),
            dataset=b.get("dataset"),
            selected=b.get("selected"),
            threshold=b["models"][b["selected"]]["threshold"] if b else None,
            results={k: b[k] for k in ("validation", "test", "challenge") if k in b}
            if b
            else {},
        )


@router.post("/try")
def preview(request: Request, contest: str, body: TrialText) -> Prediction:
    with request.app.state.pool.connection() as db, db.transaction():
        director(Store(db), contest, request)
        return Prediction.model_validate(infer(body.text, body.model))
