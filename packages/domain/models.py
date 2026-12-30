"""Validated values. All times inside the scorer are integer microseconds."""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

type ContestId = str
type ParticipantId = str
type ProblemId = str
type AttemptId = str


@dataclass(frozen=True, slots=True, order=True)
class Diagnostic:
    code: str
    subject: str = ""


class ValidationError(ValueError):
    """No partial board or impact accompanies a failed validation."""

    def __init__(self, *issues: Diagnostic):
        self.diagnostics = tuple(sorted(set(issues)))
        super().__init__(", ".join(f"{d.code} {d.subject}".rstrip() for d in self.diagnostics))


def require(condition: bool, code: str, subject: str = "") -> None:
    if not condition:
        raise ValidationError(Diagnostic(code, subject))


def identifier(value: object, field: str) -> None:
    require(
        type(value) is str and bool(value) and value == value.strip() and value.isprintable(),
        "invalid_id",
        field,
    )


def integer(value: object, minimum: int, field: str) -> None:
    require(type(value) is int and value >= minimum, "invalid_integer", field)


def _utc(value: datetime) -> datetime:
    try:
        return value.astimezone(UTC)
    except OverflowError as exc:
        raise ValidationError(Diagnostic("timestamp_out_of_range")) from exc


class Verdict(StrEnum):
    AC = "AC"
    WA = "WA"
    PENDING = "PENDING"


class ScoringPolicy(StrEnum):
    SYNTHETIC = "icpc-synthetic-v1"

    @property
    def failure_minutes(self) -> int:
        return 20


@dataclass(frozen=True, slots=True)
class ContestClock:
    start: datetime

    def __post_init__(self) -> None:
        require(
            isinstance(self.start, datetime) and self.start.utcoffset() is not None,
            "missing_offset",
        )
        object.__setattr__(self, "start", _utc(self.start))

    def elapsed_us(self, instant: datetime) -> int:
        require(instant.utcoffset() is not None, "missing_offset")
        delta = _utc(instant) - self.start
        elapsed = (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds
        require(elapsed >= 0, "before_start")
        return elapsed


@dataclass(frozen=True, slots=True)
class Contest:
    id: ContestId
    participants: frozenset[ParticipantId]
    problems: frozenset[ProblemId]
    clock: ContestClock
    policy: ScoringPolicy = ScoringPolicy.SYNTHETIC

    def __post_init__(self) -> None:
        identifier(self.id, "contest")
        require(isinstance(self.clock, ContestClock), "invalid_clock")
        require(isinstance(self.policy, ScoringPolicy), "unknown_policy")
        for field, ids in (("participants", self.participants), ("problems", self.problems)):
            require(type(ids) is frozenset, "invalid_registry", field)
            for value in ids:
                identifier(value, field)


@dataclass(frozen=True, slots=True)
class Attempt:
    contest: ContestId
    id: AttemptId
    participant: ParticipantId
    problem: ProblemId
    elapsed_us: int

    def __post_init__(self) -> None:
        identifier(self.contest, "contest")
        identifier(self.id, "attempt")
        identifier(self.participant, "participant")
        identifier(self.problem, "problem")
        integer(self.elapsed_us, 0, "elapsed_us")


@dataclass(frozen=True, slots=True)
class EvidenceRef:
    contest: ContestId
    attempt: AttemptId
    revision: int
    source: str

    def __post_init__(self) -> None:
        identifier(self.contest, "contest")
        identifier(self.attempt, "attempt")
        integer(self.revision, 1, "revision")
        identifier(self.source, "source")


@dataclass(frozen=True, slots=True)
class Revision:
    ref: EvidenceRef
    verdict: Verdict

    def __post_init__(self) -> None:
        require(isinstance(self.ref, EvidenceRef), "missing_reference")
        require(isinstance(self.verdict, Verdict), "unknown_verdict")
