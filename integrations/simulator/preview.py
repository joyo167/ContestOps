"""Independent Phase 1 scoring of an observed, closed submission prefix."""

from datetime import UTC, datetime

from integrations.simulator.tape import Tape
from intelligence.quality import clean
from packages.domain.models import (
    Attempt,
    Contest,
    ContestClock,
    EvidenceRef,
    Revision,
    Verdict,
)
from packages.domain.scoring import Board, score
from packages.domain.snapshot import Snapshot


def preview(
    t: Tape, through: float, known_at: float, expected: str | None = None
) -> tuple[str, Board]:
    if through > known_at:
        raise ValueError("Future cutoff")
    c = t.config
    observed = clean(
        Tape(
            c,
            t.documents,
            [e for e in t.events if e.submitted < through and e.arrived <= known_at],
        )
    )
    if observed.quarantine or observed.incomplete:
        raise ValueError("Incomplete evidence")
    contest = Contest(
        c.contest,
        frozenset(c.members),
        frozenset(c.scope),
        ContestClock(datetime(2000, 1, 1, tzinfo=UTC)),
    )
    attempts = [
        Attempt(e.contest, e.attempt, e.person, e.problem, round(e.submitted * 1e6))
        for e in observed.accepted
        if e.kind == "submission"
    ]
    versions = [
        Revision(EvidenceRef(e.contest, e.attempt, e.revision, e.id), Verdict(e.verdict))
        for e in observed.accepted
        if e.kind == "verdict"
    ]
    frozen = Snapshot(contest, len(versions), attempts, versions)
    if expected is not None and expected != frozen.id:
        raise ValueError("Stale preview")
    return frozen.id, score(frozen)
