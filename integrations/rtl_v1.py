"""Offline differential scoring of synthetic ContestSubmission projections only."""

from collections import defaultdict
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as InvalidInput

from packages.contracts.inputs import instant, parse_snapshot
from packages.domain.models import Diagnostic, ValidationError, require
from packages.domain.scoring import Board, score
from packages.domain.snapshot import Snapshot

# Source identifiers are opaque. Exclude the separator used in RTL's pair keys.
Id = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
Timestamp = Annotated[str, Field(pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Contest(Record):
    id: Id
    startTime: Timestamp
    endTime: Timestamp
    isPublished: bool


class Submission(Record):
    id: Id
    contestId: Id
    userId: Id
    problemId: Id
    submittedAt: Timestamp
    attemptNum: int = Field(ge=1)
    verdict: Literal["AC", "WA"]


class Event(Record):
    contestId: Id
    submissionId: Id
    order: int = Field(ge=1)
    eventId: Id
    verdict: Literal["pending", "AC", "WA"]


class Fixture(Record):
    format: Literal["rtl-synthetic-v1"]
    contest: Contest
    problemIds: list[Id]
    userIds: list[Id]
    submissions: list[Submission]
    # Required synthetic supplement. RTL's current schema lacks these facts.
    epoch: int = Field(ge=0)
    submissionCount: int = Field(ge=0)
    history: list[Event]


def snapshot(data: object) -> Snapshot:
    try:
        f = Fixture.model_validate(data)
    except InvalidInput as exc:
        raise ValidationError(Diagnostic("invalid_or_unsupported_rtl_export")) from exc
    c = f.contest
    start, end = instant(c.startTime), instant(c.endTime)
    require(c.isPublished and start < end, "invalid_contest")
    require(len(f.submissions) == f.submissionCount, "incomplete_export")
    require(len({s.id for s in f.submissions}) == len(f.submissions), "duplicate_submission")
    require(len({v.eventId for v in f.history}) == len(f.history), "duplicate_event")
    require(
        len({(v.submissionId, v.order) for v in f.history}) == len(f.history),
        "duplicate_revision",
    )
    numbers: dict[tuple[str, str], list[int]] = defaultdict(list)
    for s in f.submissions:
        require(start <= instant(s.submittedAt) <= end, "outside_window")
        numbers[s.userId, s.problemId].append(s.attemptNum)
    for group in numbers.values():
        require(sorted(group) == list(range(1, len(group) + 1)), "ambiguous_attempt_numbers")
    frozen = parse_snapshot(
        dict(
            contest=c.id,
            start=c.startTime,
            epoch=f.epoch,
            participants=f.userIds,
            problems=f.problemIds,
            attempts=[
                [a.contestId, a.id, a.userId, a.problemId, a.submittedAt, "absolute"]
                for a in f.submissions
            ],
            revisions=[
                [
                    v.contestId,
                    v.submissionId,
                    v.order,
                    v.eventId,
                    "PENDING" if v.verdict == "pending" else v.verdict,
                ]
                for v in f.history
            ],
        )
    )
    for a in f.submissions:
        require(frozen.selected[a.id].verdict.value == a.verdict, "source_mismatch")
    return frozen


def comparable_board(data: object) -> Board:
    """Only expose ranks when all rows fit and RTL's comparator is decisive."""
    board = score(snapshot(data))
    require(len(board.entries) <= 100, "truncated_upstream_board")
    require(
        len({(r.solved, r.penalty) for r in board.entries}) == len(board.entries),
        "incompatible_rank_tie",
    )
    return board
