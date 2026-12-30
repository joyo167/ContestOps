"""Shared synthetic data builders for the domain tests."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from packages.domain.models import (
    Attempt,
    Contest,
    ContestClock,
    EvidenceRef,
    Revision,
    Verdict,
)
from packages.domain.simulation import Candidate, Correction
from packages.domain.snapshot import Snapshot

AC = Verdict.AC
WA = Verdict.WA
CLOCK = ContestClock(datetime(2026, 1, 1, tzinfo=UTC))
MIN = 60_000_000
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
type Row = tuple[str, str, int, Verdict]


def fixture() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "problem-c.json").read_text())
    return data


def frozen(rows: list[Row]) -> Snapshot:
    contest = Contest("c", frozenset(r[0] for r in rows), frozenset({"A", "C"}), CLOCK)
    attempts = [
        Attempt("c", str(i), player, problem, time)
        for i, (player, problem, time, _) in enumerate(rows)
    ]
    revisions = [
        Revision(EvidenceRef("c", str(i), 1, "event-" + str(i)), row[3])
        for i, row in enumerate(rows)
    ]
    return Snapshot(contest, 1, attempts, revisions)


def batch(
    snapshot: Snapshot, changes: dict[str, Verdict]
) -> tuple[Correction, list[Candidate]]:
    scope = Correction(snapshot.contest.id, "C", snapshot.id, "v1")
    return scope, [
        Candidate(scope, r.ref, changes.get(sid, r.verdict))
        for sid, r in snapshot.selected.items()
        if snapshot.attempts[sid].problem == "C"
    ]
