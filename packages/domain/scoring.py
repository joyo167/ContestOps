"""Deterministic scoring over complete, frozen membership."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .models import Attempt, AttemptId, EvidenceRef, ParticipantId, ProblemId, Verdict
from .snapshot import Snapshot

type Pair = tuple[ParticipantId, ProblemId]


@dataclass(frozen=True, slots=True)
class PairScore:
    first_ac: EvidenceRef | None
    accepted_us: int | None
    charged: frozenset[EvidenceRef]
    penalty: int


@dataclass(frozen=True, slots=True)
class Entry:
    participant: ParticipantId
    rank: int
    solved: int
    penalty: int


@dataclass(frozen=True, slots=True)
class Board:
    snapshot_id: str
    pairs: Mapping[Pair, PairScore]
    entries: tuple[Entry, ...]
    proposal_version: str | None = None

    @property
    def solved_pairs(self) -> int:
        return sum(row.solved for row in self.entries)


def _score_pairs(
    snapshot: Snapshot, overlay: Mapping[AttemptId, Verdict]
) -> Mapping[Pair, PairScore]:
    first: dict[Pair, Attempt | None] = {}
    failures: dict[Pair, set[EvidenceRef]] = defaultdict(set)
    for sid, a in snapshot.attempts.items():
        previous = first.setdefault((a.participant, a.problem), None)
        if overlay.get(sid, snapshot.selected[sid].verdict) is Verdict.AC and (
            previous is None or (a.elapsed_us, sid) < (previous.elapsed_us, previous.id)
        ):
            first[a.participant, a.problem] = a

    for sid, a in snapshot.attempts.items():
        key = a.participant, a.problem
        ac = first[key]
        # By construction every settled attempt before this AC is a failure.
        if ac is not None and a.elapsed_us < ac.elapsed_us:
            failures[key].add(snapshot.selected[sid].ref)

    pairs = {}
    for key, ac in first.items():
        charged = frozenset(failures.get(key, ()))
        if ac is None:
            pairs[key] = PairScore(None, None, charged, 0)
        else:
            penalty = (
                ac.elapsed_us // 60_000_000
                + len(charged) * snapshot.contest.policy.failure_minutes
            )
            pairs[key] = PairScore(
                snapshot.selected[ac.id].ref, ac.elapsed_us, charged, penalty
            )
    return MappingProxyType(pairs)


def rank(pairs: Mapping[Pair, PairScore]) -> tuple[Entry, ...]:
    totals: dict[str, tuple[int, int]] = {}
    for (pid, _), score in pairs.items():
        if score.first_ac is not None:
            solved, penalty = totals.get(pid, (0, 0))
            totals[pid] = solved + 1, penalty + score.penalty
    order = sorted(totals, key=lambda p: (-totals[p][0], totals[p][1], p.encode("utf-8")))
    return tuple(Entry(pid, i, *totals[pid]) for i, pid in enumerate(order, 1))


def score_pairs(snapshot: Snapshot) -> Mapping[Pair, PairScore]:
    return _score_pairs(snapshot, {})


def score(snapshot: Snapshot) -> Board:
    pairs = score_pairs(snapshot)
    return Board(snapshot.id, pairs, rank(pairs))
