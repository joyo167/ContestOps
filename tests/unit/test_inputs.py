import json
from dataclasses import FrozenInstanceError, replace
from datetime import datetime
from typing import Any

import pytest

from packages.contracts.inputs import elapsed_us, instant, parse_candidates, parse_snapshot
from packages.domain.models import ContestClock, Revision, ValidationError, Verdict
from packages.domain.scoring import score
from packages.domain.simulation import Correction
from packages.domain.snapshot import Snapshot

from .helpers import AC, CLOCK, FIXTURES, MIN, WA, fixture, frozen


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        ("1.000001", "s", 1_000_001),
        ("1.001", "ms", 1001),
        (5, "us", 5),
        ("0.5", "min", 30_000_000),
        ("2026-01-01T05:30:00.000001+05:30", "absolute", 1),
        ("2026-01-01T00:01:00Z", "absolute", MIN),
    ],
)
def test_exact_time(value: object, unit: str, expected: int) -> None:
    assert elapsed_us(value, unit, CLOCK) == expected


@pytest.mark.parametrize(
    ("value", "unit"),
    [
        ("2025-12-31T23:59:59.999999Z", "absolute"),
        ("2026-01-01T00:00:00", "absolute"),
        ("2026-01-01T00:00:00.0000001Z", "absolute"),
        ("2026-02-30T00:00:00Z", "absolute"),
        ("2026-01-01T00:00:00+01:60", "absolute"),
        (30, "absolute"),
        (True, "min"),
        (1.1, "ms"),
        (0, ""),
        (-1, "us"),
        ("0.1", "us"),
        ("0.0001", "ms"),
        ("1e3", "s"),
        ("Nan", "s"),
    ],
)
def test_invalid_time(value: object, unit: str) -> None:
    with pytest.raises(ValidationError):
        elapsed_us(value, unit, CLOCK)


def test_naive_clock_and_instant() -> None:
    with pytest.raises(ValidationError, match="missing_offset"):
        ContestClock(datetime(2026, 1, 1))
    with pytest.raises(ValidationError, match="missing_offset"):
        CLOCK.elapsed_us(datetime(2026, 1, 1))
    assert instant("2026-01-01T00:00:00Z") == CLOCK.start


@pytest.mark.parametrize(
    "case", json.loads((FIXTURES / "boundaries.json").read_text()), ids=lambda c: c["name"]
)
def test_boundary_fixture(case: dict[str, Any]) -> None:
    def calculate() -> int:
        rows = [
            ("p", "C", elapsed_us(t, "s", CLOCK), Verdict(v))
            for t, v in zip(case["times_s"], case["states"], strict=True)
        ]
        return score(frozen(rows)).entries[0].penalty

    if "error" in case:
        with pytest.raises(ValidationError, match=case["error"]):
            calculate()
    else:
        assert calculate() == case["penalty"]


@pytest.mark.parametrize(
    ("key", "value", "reason"),
    [
        ("contest", " ", "invalid_id"),
        ("participants", ["Ada", "Ada"], "duplicate_id"),
        ("participants", ["Ada", "Ben"], "unknown_participant"),
        ("problems", ["A"], "unknown_problem"),
        ("epoch", True, "expected_integer"),
        ("epoch", -1, "invalid_integer"),
        ("start", 0, "expected_string"),
        ("attempts", None, "expected_list"),
        ("attempts", [[]], "invalid_row"),
        ("revisions", [], "missing_verdict"),
    ],
)
def test_registry_validation(key: str, value: object, reason: str) -> None:
    data = fixture()["snapshot"]
    data[key] = value
    with pytest.raises(ValidationError, match=reason):
        parse_snapshot(data)


@pytest.mark.parametrize(
    ("key", "column", "value", "reason"),
    [
        ("attempts", 0, "other", "foreign_contest"),
        ("attempts", 1, "", "invalid_id"),
        ("attempts", 2, "x", "unknown_participant"),
        ("attempts", 3, "x", "unknown_problem"),
        ("attempts", 4, -1, "invalid_time"),
        ("revisions", 0, "other", "foreign_contest"),
        ("revisions", 1, "s0", "orphan_revision"),
        ("revisions", 2, 0, "invalid_integer"),
        ("revisions", 3, "", "invalid_id"),
        ("revisions", 4, "CE", "unknown_verdict"),
        ("revisions", 4, "PENDING", "pending"),
    ],
)
def test_invalid_delivery(key: str, column: int, value: object, reason: str) -> None:
    data = fixture()["snapshot"]
    data[key][0][column] = value
    with pytest.raises(ValidationError, match=reason):
        parse_snapshot(data)


def test_incomplete_contract() -> None:
    data = fixture()["batch"]
    del data["snapshot_id"]
    with pytest.raises(ValidationError, match="invalid_fields"):
        parse_candidates(data, Correction("contest", "A", "snapshot", "proposal"))


@pytest.mark.parametrize(
    ("field", "value"), [("participant", "Ben"), ("problem", "C"), ("elapsed_us", 1)]
)
def test_conflicting_attempt(field: str, value: Any) -> None:
    snap = parse_snapshot(fixture()["snapshot"])
    conflict = replace(snap.attempts["s1"], **{field: value})
    with pytest.raises(ValidationError, match="conflicting_attempt"):
        Snapshot(snap.contest, 1, [*snap.attempts.values(), conflict], snap.history)


def test_revision_order_duplicates_and_history() -> None:
    original = frozen([("x", "A", MIN, AC)])
    attempt = original.attempts["0"]
    first = original.selected["0"]
    second = Revision(replace(first.ref, revision=2, source="e2"), WA)
    pending = replace(first, verdict=Verdict.PENDING)
    new = Snapshot(original.contest, 2, [attempt, attempt], [second, pending, second, pending])
    assert new == Snapshot(original.contest, 2, [attempt], [pending, second])
    assert new.history == {pending, second}
    assert new.selected["0"] == second
    assert not score(new).entries
    assert score(original).entries[0].solved == 1
    assert new.id != original.id
    assert Snapshot(original.contest, 3, [attempt], new.history).id != new.id
    assert Snapshot(original.contest, 2, [attempt], [first, second]).id != new.id


def test_gap_and_conflict_are_explicit() -> None:
    s = frozen([("x", "A", 0, AC)])
    first = s.selected["0"]
    third = Revision(replace(first.ref, revision=3), AC)
    with pytest.raises(ValidationError) as exc:
        Snapshot(s.contest, 1, s.attempts.values(), [third, first, replace(first, verdict=WA)])
    assert {d.code for d in exc.value.diagnostics} == {"revision_gap", "conflicting_revision"}


def test_nested_evidence_is_frozen() -> None:
    data = fixture()["snapshot"]
    snap = parse_snapshot(data)
    board = score(snap)
    data["revisions"].clear()
    data["attempts"][0][1] = "tampered"
    assert len(snap.history) == 7
    assert snap.attempts["s1"].id == "s1"
    with pytest.raises(FrozenInstanceError):
        snap.attempts["s1"].elapsed_us = 5  # type: ignore[misc]  # exercise runtime freeze
    with pytest.raises(TypeError):
        mutate(snap.selected)
    with pytest.raises(TypeError):
        mutate(board.pairs)
    with pytest.raises(ValidationError, match="invalid_registry"):
        replace(snap.contest, participants=set(snap.contest.participants))  # type: ignore[arg-type]


def mutate(mapping: Any) -> None:
    mapping["x"] = None


def test_conflicting_pending_diagnostics_are_order_independent() -> None:
    snap = frozen([("A", "C", 1, AC)])
    settled = snap.selected["0"]
    pending = replace(settled, verdict=Verdict.PENDING)
    for history in ([pending, settled], [settled, pending]):
        with pytest.raises(ValidationError) as error:
            Snapshot(snap.contest, 1, snap.attempts.values(), history)
        assert [d.code for d in error.value.diagnostics] == ["conflicting_revision"]


def test_utc_conversion_underflow_is_diagnostic() -> None:
    with pytest.raises(ValidationError, match="timestamp_out_of_range"):
        ContestClock(instant("0001-01-01T00:00:00+01:00"))
