"""Private, whole-problem counterfactuals. No authority to publish or approve."""

from collections.abc import Iterable
from dataclasses import dataclass

from .models import (
    Diagnostic,
    EvidenceRef,
    ParticipantId,
    ValidationError,
    Verdict,
    identifier,
    require,
)
from .scoring import Board, Entry, _score_pairs, rank, score
from .snapshot import Snapshot


@dataclass(frozen=True, slots=True)
class Correction:
    contest: str
    problem: str
    snapshot_id: str
    proposal_version: str

    def __post_init__(self) -> None:
        identifier(self.contest, "contest")
        identifier(self.problem, "problem")
        identifier(self.snapshot_id, "snapshot")
        identifier(self.proposal_version, "proposal")

    def affected(self, current: Snapshot) -> frozenset[str]:
        require(self.contest == current.contest.id, "foreign_contest")
        require(self.snapshot_id == current.id, "stale_snapshot")
        require(self.problem in current.contest.problems, "unknown_problem")
        return frozenset(a.id for a in current.attempts.values() if a.problem == self.problem)


@dataclass(frozen=True, slots=True)
class Candidate:
    scope: Correction
    original: EvidenceRef
    verdict: Verdict

    def __post_init__(self) -> None:
        require(isinstance(self.scope, Correction), "missing_scope")
        require(isinstance(self.original, EvidenceRef), "missing_reference")
        require(isinstance(self.verdict, Verdict), "unknown_verdict")


@dataclass(frozen=True, slots=True)
class Difference:
    participant: ParticipantId
    original: Entry | None
    trial: Entry | None

    @property
    def movement(self) -> int | None:
        if self.original and self.trial:
            return self.original.rank - self.trial.rank
        return None

    @property
    def penalty_change(self) -> int:
        return (self.trial.penalty if self.trial else 0) - (
            self.original.penalty if self.original else 0
        )

    @property
    def score_changed(self) -> bool:
        return (
            self.original is None
            or self.trial is None
            or self.original.solved != self.trial.solved
            or self.penalty_change != 0
        )


@dataclass(frozen=True, slots=True)
class Impact:
    differences: tuple[Difference, ...]
    changed_verdicts: frozenset[str]
    direct: frozenset[str]
    indirect: frozenset[str]
    unchanged: frozenset[str]
    entrants: frozenset[str]
    departures: frozenset[str]
    top_entered: frozenset[str]
    top_left: frozenset[str]

    @property
    def changed_ranks(self) -> int:
        return sum(bool(d.movement) for d in self.differences)

    @property
    def changed_scores(self) -> int:
        return sum(d.score_changed for d in self.differences)


@dataclass(frozen=True, slots=True)
class Simulation:
    scope: Correction
    candidates: frozenset[Candidate]
    affected: frozenset[str]
    original: Board
    trial: Board
    impact: Impact

    def check_current(self, current: Snapshot, proposal_version: str) -> None:
        """Pure freshness precondition only. Persistence must recheck under lock."""
        require(self.scope.snapshot_id == current.id, "stale_snapshot")
        require(self.scope.proposal_version == proposal_version, "stale_proposal")


def _validate(
    snapshot: Snapshot,
    scope: Correction,
    affected: frozenset[str],
    candidates: Iterable[Candidate],
) -> dict[str, Candidate]:
    issues = []
    seen: set[str] = set()
    valid: dict[str, Candidate] = {}
    for candidate in candidates:
        require(isinstance(candidate, Candidate), "invalid_candidate")
        ref = candidate.original
        sid = ref.attempt
        if sid in seen:
            issues.append(Diagnostic("duplicate_candidate", sid))
        seen.add(sid)
        if ref.contest != scope.contest or candidate.scope.contest != scope.contest:
            issues.append(Diagnostic("foreign_contest", sid))
        elif sid not in affected or candidate.scope.problem != scope.problem:
            issues.append(Diagnostic("outside_scope", sid))
        elif candidate.scope.snapshot_id != snapshot.id:
            issues.append(Diagnostic("stale_snapshot", sid))
        elif candidate.scope.proposal_version != scope.proposal_version:
            issues.append(Diagnostic("stale_proposal", sid))
        elif ref != snapshot.selected[sid].ref:
            issues.append(Diagnostic("wrong_revision", sid))
        elif candidate.verdict is Verdict.PENDING:
            issues.append(Diagnostic("pending_candidate", sid))
        else:
            valid[sid] = candidate
    issues.extend(Diagnostic("missing_candidate", sid) for sid in affected - seen)
    if issues:
        raise ValidationError(*issues)
    return valid


def compare_boards(
    original: Board, trial: Board, changed: frozenset[str], direct: frozenset[str], k: int
) -> Impact:
    before = {e.participant: e for e in original.entries}
    after = {e.participant: e for e in trial.entries}
    # Preserve original rank order, then add entrants in trial order.
    rows = tuple(Difference(pid, before.get(pid), after.get(pid)) for pid in before | after)
    indirect = frozenset(
        d.participant for d in rows if d.movement and d.participant not in direct
    )
    unchanged = frozenset(
        d.participant for d in rows if d.original == d.trial and d.participant not in direct
    )
    old_top = frozenset(e.participant for e in original.entries[:k])
    new_top = frozenset(e.participant for e in trial.entries[:k])
    return Impact(
        rows,
        changed,
        direct,
        indirect,
        unchanged,
        frozenset(after.keys() - before.keys()),
        frozenset(before.keys() - after.keys()),
        new_top - old_top,
        old_top - new_top,
    )


def simulate(
    snapshot: Snapshot, scope: Correction, candidates: Iterable[Candidate], *, top_k: int = 100
) -> Simulation:
    require(type(top_k) is int and top_k > 0, "invalid_top_k")
    require(isinstance(scope, Correction), "missing_scope")
    affected = scope.affected(snapshot)
    checked = _validate(snapshot, scope, affected, candidates)
    overlay = {sid: c.verdict for sid, c in checked.items()}
    changed = frozenset(
        sid for sid, v in overlay.items() if v != snapshot.selected[sid].verdict
    )
    direct = frozenset(snapshot.attempts[sid].participant for sid in changed)
    original = score(snapshot)
    pairs = _score_pairs(snapshot, overlay)
    trial = Board(snapshot.id, pairs, rank(pairs), scope.proposal_version)
    return Simulation(
        scope,
        frozenset(checked.values()),
        affected,
        original,
        trial,
        compare_boards(original, trial, changed, direct, top_k),
    )
