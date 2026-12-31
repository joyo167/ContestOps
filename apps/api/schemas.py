from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Health(BaseModel):
    status: Literal["ok", "ready"]


class Error(BaseModel):
    code: str
    message: str
    request_id: str


class Page[T](BaseModel):
    total: int
    items: list[T]


class SnapshotInfo(BaseModel):
    snapshot: str
    epoch: int
    policy: str
    observed: datetime
    source: str


class Contest(SnapshotInfo):
    contest: str
    title: str
    starts: datetime
    minutes: int
    participants: int


class Statement(BaseModel):
    problem: str
    version: int
    rule: str
    ambiguous: bool


class Problem(BaseModel):
    problem: str
    title: str
    attempts: int
    accepted: int


class Submission(BaseModel):
    attempt: str
    problem: str
    participant: str
    elapsed_us: int
    revision: int
    verdict: str
    event: str


class Revision(BaseModel):
    revision: int
    event: str
    verdict: str
    epoch: int


class Incident(Statement):
    incident: str
    title: str
    status: str
    severity: str
    updated: datetime
    narrative: str
    complaints: int
    affected: int
    trace: bool


class Complaint(BaseModel):
    complaint: str
    participant: str
    problem: str
    reported: datetime
    body: str
    incidents: list[str]


class Reports(Page[Complaint]):
    counts: dict[str, int]
    reporters: int


class Bucket(BaseModel):
    minute: int
    accepted: int
    wrong: int


class Overview(BaseModel):
    contest: Contest
    problems: list[Problem]
    incidents: list[Incident]
    activity: list[Bucket]
    complaints: int
    submissions: int
    accepted: int
    wrong: int


class Window(BaseModel):
    start: int
    end: int


class Trace(BaseModel):
    bits: str
    observed: str
    expected: str
    windows: list[Window]
    pattern: str
    first_divergence: int | None
    source: str
    ambiguous: bool


class Replacement(BaseModel):
    attempt: str
    verdict: str
    revision: int


class Proposal(BaseModel):
    proposal: str
    label: str
    incident: str
    problem: str
    snapshot: str
    candidates: list[Replacement]
    missing: list[str]
    duplicates: list[str]
    blocked: str | None
    available: bool


class Evidence(BaseModel):
    case: Incident
    snapshot: SnapshotInfo
    trace: Trace | None
    attempts: list[Submission]
    complaints: list[Complaint]
    proposals: list[Proposal]


class Pair(BaseModel):
    problem: str
    accepted_us: int | None
    first_ac: str | None
    charged: list[str]
    penalty: int


class Row(BaseModel):
    participant: str
    rank: int
    solved: int
    penalty: int
    pairs: list[Pair]


class Board(Page[Row]):
    snapshot: str
    proposal: str | None


class Change(BaseModel):
    participant: str
    original: Row | None
    trial: Row | None
    movement: int | None
    penalty_change: int
    kind: str


class Impact(BaseModel):
    changed_verdicts: list[str]
    changed_scores: int
    changed_ranks: int
    direct: list[str]
    indirect: list[str]
    entrants: list[str]
    departures: list[str]
    top_entered: list[str]
    top_left: list[str]


class Comparison(BaseModel):
    snapshot: str
    changes: list[Change]
    impact: Impact


class Result(Comparison):
    proposal: str


class Override(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    attempt: str
    revision: int = Field(ge=1)
    event: str
    verdict: Literal["AC", "WA"]


class ScenarioInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    snapshot: str = Field(pattern="^[0-9a-f]{64}$")
    contest: str
    incident: str
    problem: str
    overrides: list[Override]


class ScenarioRequest(ScenarioInput):
    reference: ScenarioInput | None = None


class ScenarioResult(Comparison):
    scenario: str
    reference: str | None
    covered: int
    calculation_ms: float
    mode: Literal["hypothetical"] = "hypothetical"


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    proposal: str = Field(pattern="^[a-z0-9-]{1,64}$")
    snapshot: str = Field(pattern="^[0-9a-f]{64}$")
    mode: Literal["private"] = "private"
