"""Freeze source history separately from the two scoring passes."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from json import dumps
from types import MappingProxyType

from .models import (
    Attempt,
    AttemptId,
    Contest,
    Diagnostic,
    Revision,
    ValidationError,
    Verdict,
    integer,
    require,
)


@dataclass(frozen=True, slots=True, init=False)
class Snapshot:
    contest: Contest
    epoch: int
    attempts: Mapping[AttemptId, Attempt]
    history: frozenset[Revision]
    selected: Mapping[AttemptId, Revision]
    id: str

    def __init__(
        self,
        contest: Contest,
        epoch: int,
        attempts: Iterable[Attempt],
        revisions: Iterable[Revision],
    ) -> None:
        require(isinstance(contest, Contest), "invalid_contest")
        integer(epoch, 0, "epoch")
        members: dict[str, Attempt] = {}
        issues: list[Diagnostic] = []
        for a in attempts:
            require(isinstance(a, Attempt), "invalid_attempt")
            if a.contest != contest.id:
                issues.append(Diagnostic("foreign_contest", a.id))
            if a.participant not in contest.participants:
                issues.append(Diagnostic("unknown_participant", a.id))
            if a.problem not in contest.problems:
                issues.append(Diagnostic("unknown_problem", a.id))
            if members.setdefault(a.id, a) != a:
                issues.append(Diagnostic("conflicting_attempt", a.id))

        history: dict[tuple[str, int], Revision] = {}
        latest: dict[str, Revision] = {}
        counts: dict[str, int] = {}
        conflicts: set[str] = set()
        for revision in revisions:
            require(isinstance(revision, Revision), "invalid_revision")
            ref = revision.ref
            sid = ref.attempt
            if ref.contest != contest.id:
                issues.append(Diagnostic("foreign_contest", sid))
            if sid not in members:
                issues.append(Diagnostic("orphan_revision", sid))
            key = (sid, ref.revision)
            if key in history:
                if history[key] != revision:
                    conflicts.add(sid)
                    issues.append(Diagnostic("conflicting_revision", sid))
                continue
            history[key] = revision
            counts[sid] = counts.get(sid, 0) + 1
            if sid not in latest or ref.revision > latest[sid].ref.revision:
                latest[sid] = revision
        for sid in members:
            if sid not in latest:
                issues.append(Diagnostic("missing_verdict", sid))
                continue
            # Distinct positive revision numbers are gapless iff count == maximum.
            if counts[sid] != latest[sid].ref.revision:
                issues.append(Diagnostic("revision_gap", sid))
            # A conflicted stream has no authoritative state, regardless of arrival order.
            if sid not in conflicts and latest[sid].verdict is Verdict.PENDING:
                issues.append(Diagnostic("pending", sid))
        if issues:
            raise ValidationError(*issues)

        object.__setattr__(self, "contest", contest)
        object.__setattr__(self, "epoch", epoch)
        object.__setattr__(self, "attempts", MappingProxyType(members))
        object.__setattr__(self, "history", frozenset(history.values()))
        object.__setattr__(self, "selected", MappingProxyType(latest))
        object.__setattr__(self, "id", self._fingerprint())

    def _fingerprint(self) -> str:
        """Order by identity only at freeze time, never by submission time."""
        c = self.contest
        records = (
            "contestops-snapshot-v1",
            c.id,
            c.clock.start.isoformat(),
            c.policy,
            self.epoch,
            sorted(c.participants),
            sorted(c.problems),
            sorted(
                (a.id, a.participant, a.problem, a.elapsed_us) for a in self.attempts.values()
            ),
            sorted(
                (v.ref.attempt, v.ref.revision, v.ref.source, v.verdict) for v in self.history
            ),
        )
        return sha256(dumps(records, separators=(",", ":")).encode()).hexdigest()
