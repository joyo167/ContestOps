from dataclasses import FrozenInstanceError, replace

import pytest

from packages.contracts.inputs import parse_candidates, parse_snapshot
from packages.domain.models import Revision, ValidationError, Verdict
from packages.domain.scoring import Entry, score
from packages.domain.simulation import Candidate, Correction, simulate
from packages.domain.snapshot import Snapshot

from .helpers import AC, MIN, WA, batch, fixture, frozen


def reference_case() -> tuple[Snapshot, Correction, tuple[Candidate, ...]]:
    data = fixture()
    snap = parse_snapshot(data["snapshot"])
    scope = Correction(snap.contest.id, data["problem"], snap.id, data["proposal_version"])
    return snap, scope, parse_candidates(data["batch"], scope)


def test_seven_attempts() -> None:
    snap, scope, results = reference_case()
    sim = simulate(snap, scope, results)
    assert sim.original.entries == (
        Entry("Ben", 1, 2, 42),
        Entry("Ada", 2, 2, 70),
        Entry("Cam", 3, 1, 15),
    )
    assert sim.trial.entries == (
        Entry("Ada", 1, 2, 30),
        Entry("Ben", 2, 1, 12),
        Entry("Cam", 3, 1, 15),
    )
    assert (sim.original.solved_pairs, sim.trial.solved_pairs) == (5, 4)
    ada = sim.original.pairs["Ada", "C"]
    assert ada.first_ac == snap.selected["s6"].ref
    assert ada.charged == {snap.selected["s4"].ref}
    assert not sim.trial.pairs["Ada", "C"].charged
    assert sim.trial.proposal_version == scope.proposal_version
    assert sim.affected == {"s4", "s5", "s6", "s7"}
    impact = sim.impact
    assert impact.changed_verdicts == {"s4", "s5"}
    assert impact.direct == {"Ada", "Ben"} and not impact.indirect
    assert impact.unchanged == {"Cam"}
    assert impact.changed_scores == impact.changed_ranks == 2
    assert [(d.participant, d.movement, d.penalty_change) for d in impact.differences] == [
        ("Ben", -1, -30),
        ("Ada", 1, -40),
        ("Cam", 0, 0),
    ]
    assert sim == simulate(snap, scope, reversed(results))
    assert score(snap) == sim.original


def test_candidate_immutability() -> None:
    snap, scope, results = reference_case()
    mutable = list(results)
    sim = simulate(snap, scope, mutable)
    mutable.clear()
    assert len(sim.candidates) == 4
    with pytest.raises(FrozenInstanceError):
        results[0].original.source = "changed"  # type: ignore[misc]  # exercise runtime freeze
    with pytest.raises(FrozenInstanceError):
        results[0].verdict = WA  # type: ignore[misc]  # exercise runtime freeze


@pytest.mark.parametrize(
    "case",
    [
        "duplicate_candidate",
        "missing_candidate",
        "outside_scope",
        "foreign_contest",
        "wrong_revision",
        "pending_candidate",
        "stale_snapshot",
        "stale_proposal",
    ],
)
def test_invalid_candidates(case: str) -> None:
    snap, scope, results = reference_case()
    first, *rest = results
    replacements = {
        "duplicate_candidate": [first, first, *rest],
        "missing_candidate": rest,
        "outside_scope": [replace(first, original=snap.selected["s1"].ref), *rest],
        "foreign_contest": [
            replace(first, original=replace(first.original, contest="other")),
            *rest,
        ],
        "wrong_revision": [replace(first, original=replace(first.original, revision=2)), *rest],
        "pending_candidate": [replace(first, verdict=Verdict.PENDING), *rest],
        "stale_snapshot": [replace(first, scope=replace(scope, snapshot_id="old")), *rest],
        "stale_proposal": [replace(first, scope=replace(scope, proposal_version="old")), *rest],
    }
    with pytest.raises(ValidationError, match=case):
        simulate(snap, scope, replacements[case])


def test_equal_length_does_not_imply_coverage() -> None:
    snap, scope, results = reference_case()
    with pytest.raises(ValidationError) as exc:
        simulate(snap, scope, (*results[:2], results[3], results[3]))
    assert [(d.code, d.subject) for d in exc.value.diagnostics] == [
        ("duplicate_candidate", "s7"),
        ("missing_candidate", "s6"),
    ]
    with pytest.raises(ValidationError, match="unknown_verdict"):
        replace(results[0], verdict="AC")  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="foreign_contest"):
        simulate(snap, replace(scope, contest="other"), results)
    with pytest.raises(ValidationError, match="unknown_problem"):
        simulate(snap, replace(scope, problem="D"), results)
    with pytest.raises(ValidationError, match="invalid_top_k"):
        simulate(snap, scope, results, top_k=0)


def test_new_revision_invalidates_old_preview() -> None:
    snap, scope, results = reference_case()
    preview = simulate(snap, scope, results)
    preview.check_current(snap, scope.proposal_version)
    newer = Revision(replace(snap.selected["s5"].ref, revision=2, source="event-8"), WA)
    current = Snapshot(
        snap.contest, snap.epoch + 1, snap.attempts.values(), [*snap.history, newer]
    )
    with pytest.raises(ValidationError, match="stale_snapshot"):
        simulate(current, scope, results)
    with pytest.raises(ValidationError, match="stale_snapshot"):
        preview.check_current(current, scope.proposal_version)
    with pytest.raises(ValidationError, match="stale_proposal"):
        preview.check_current(snap, "new")
    assert preview.original == score(snap)
    assert preview.original != score(current)


def test_entry_and_departure() -> None:
    snap = frozen([("A", "C", MIN, AC), ("B", "C", 2 * MIN, WA)])
    impact = simulate(snap, *batch(snap, {"0": WA, "1": AC})).impact
    assert impact.entrants == {"B"} and impact.departures == {"A"}
    assert impact.changed_ranks == 0 and impact.changed_scores == 2
    assert all(d.movement is None for d in impact.differences)
    assert impact.differences[0].trial is None
    assert impact.differences[1].original is None
    assert [d.penalty_change for d in impact.differences] == [-1, 2]


def test_boundary_and_indirect_changes() -> None:
    rows = [(str(i), "A", i * 2 * MIN, AC) for i in range(1, 101)]
    rows.extend([("101", "C", 197 * MIN, WA), ("101", "C", 202 * MIN, AC)])
    snap = frozen(rows)
    sim = simulate(snap, *batch(snap, {"100": AC}))
    assert sim.original.entries[100].participant == "101"
    assert sim.trial.entries[98].participant == "101"
    assert sim.impact.changed_ranks == 3 and sim.impact.changed_scores == 1
    assert sim.impact.direct == sim.impact.top_entered == {"101"}
    assert sim.impact.indirect == {"99", "100"}
    assert sim.impact.top_left == {"100"} and not sim.impact.departures
    assert len(sim.impact.unchanged) == 98


def test_empty_and_unsolved() -> None:
    for snap in [frozen([]), frozen([("p", "C", 1, WA)])]:
        sim = simulate(snap, *batch(snap, {}))
        assert not sim.original.entries and not sim.impact.differences
        assert sim.impact.changed_ranks == 0


def test_later_verdict_change_can_have_no_score_effect() -> None:
    snap = frozen([("A", "C", MIN, AC), ("A", "C", 2 * MIN, AC)])
    impact = simulate(snap, *batch(snap, {"1": WA})).impact
    assert impact.direct == {"A"} and not impact.unchanged
    assert impact.changed_ranks == impact.changed_scores == 0


def test_every_proper_subset_of_reference_batch_fails() -> None:
    snap, scope, results = reference_case()
    for mask in range((1 << len(results)) - 1):
        subset = [c for i, c in enumerate(results) if mask & (1 << i)]
        with pytest.raises(ValidationError, match="missing_candidate"):
            simulate(snap, scope, subset)


def test_candidate_source_and_foreign_batch() -> None:
    data = fixture()["batch"]
    snap, scope, results = reference_case()
    data["contest"] = "other"
    with pytest.raises(ValidationError, match="foreign_contest"):
        simulate(snap, scope, parse_candidates(data, scope))
    first, *rest = results
    with pytest.raises(ValidationError, match="wrong_revision"):
        simulate(
            snap,
            scope,
            [replace(first, original=replace(first.original, source="spoof")), *rest],
        )
    data["contest"] = scope.contest
    data["results"][0][-1] = "unsupported"
    with pytest.raises(ValidationError, match="unknown_verdict"):
        parse_candidates(data, scope)


def test_empty_delivery_still_requires_matching_identity() -> None:
    data = fixture()["batch"]
    _, scope, _ = reference_case()
    data["results"] = []
    data["proposal_version"] = "old"
    with pytest.raises(ValidationError, match="stale_proposal"):
        parse_candidates(data, scope)
