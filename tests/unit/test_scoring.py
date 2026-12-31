"""Compare with an intentionally simple chronological oracle on small inputs."""

from itertools import product
from random import Random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from packages.domain.models import Verdict
from packages.domain.scoring import Entry, score
from packages.domain.simulation import simulate
from packages.domain.snapshot import Snapshot

from .helpers import AC, MIN, WA, Row, batch, frozen


def chronological(
    rows: list[Row],
) -> tuple[tuple[Entry, ...], dict[tuple[str, str], tuple[str | None, set[str], int]]]:
    """Scan sorted buckets independently, including all earlier non-ACs."""
    totals: dict[str, list[int]] = {}
    evidence: dict[tuple[str, str], tuple[str | None, set[str], int]] = {}
    for pid, problem in {(r[0], r[1]) for r in rows}:
        ordered = sorted(
            (r[2], str(i), r[3]) for i, r in enumerate(rows) if r[:2] == (pid, problem)
        )
        evidence[pid, problem] = None, set(), 0
        for time, sid, state in ordered:
            if state == AC:
                failures = {other for t, other, v in ordered if v == WA and t < time}
                minutes = time // 1_000_000 // 60 + 20 * len(failures)
                totals.setdefault(pid, []).append(minutes)
                evidence[pid, problem] = sid, failures, minutes
                break
    ranked = sorted((-len(p), sum(p), k.encode()) for k, p in totals.items())
    return tuple(
        Entry(pid.decode(), i, -count, penalty)
        for i, (count, penalty, pid) in enumerate(ranked, 1)
    ), evidence


def check(rows: list[Row]) -> None:
    snap = frozen(rows)
    board = score(snap)
    entries, pairs = chronological(rows)
    assert board.entries == entries
    assert {
        key: (
            p.first_ac.attempt if p.first_ac else None,
            {ref.attempt for ref in p.charged},
            p.penalty,
        )
        for key, p in board.pairs.items()
    } == pairs
    assert board.solved_pairs <= len(pairs)


def test_exhaustive_small_inputs() -> None:
    options = list(product(["A", "B"], ["C"], [MIN - 1, MIN, MIN + 1], [WA, AC]))
    for n in range(4):
        for rows in product(options, repeat=n):
            check(list(rows))


def test_seeded_multiplayer() -> None:
    rng = Random(20261230)
    for _ in range(300):
        check(
            [
                (
                    rng.choice("abcé"),
                    rng.choice("AC"),
                    rng.randrange(0, 10 * MIN),
                    rng.choice((AC, WA)),
                )
                for _ in range(rng.randrange(60))
            ]
        )


def test_ordinal_utf8_order_and_equal_time() -> None:
    rows = [(pid, "C", MIN, AC) for pid in ["é", "Z", "z", "10", "2", "e\u0301"]]
    snap = frozen([*rows, ("Z", "C", MIN, WA), ("Z", "C", MIN, AC)])
    board = score(snap)
    assert [e.participant for e in board.entries] == ["10", "2", "Z", "e\u0301", "z", "é"]
    assert [e.rank for e in board.entries] == list(range(1, 7))
    pair = board.pairs["Z", "C"]
    assert pair.first_ac == snap.selected["1"].ref and not pair.charged


@pytest.mark.parametrize(
    ("times", "penalty"), [((601, 659), 30), ((659, 601), 10), ((630, 630), 10)]
)
def test_compare_before_flooring(times: tuple[int, int], penalty: int) -> None:
    snap = frozen([("x", "A", times[0] * 1_000_000, WA), ("x", "A", times[1] * 1_000_000, AC)])
    assert score(snap).entries[0].penalty == penalty


@settings(max_examples=120, derandomize=True, deadline=None)
@given(
    st.lists(
        st.tuples(
            st.sampled_from(["é", "a", "Z"]),
            st.sampled_from(["A", "C"]),
            st.one_of(st.integers(0, 2 * MIN), st.sampled_from([0, MIN - 1, MIN, MIN + 1])),
            st.sampled_from([WA, AC]),
        ),
        max_size=35,
    ),
    st.randoms(),
)
def test_permutation_and_zero_impact(rows: list[Row], rng: Random) -> None:
    check(rows)
    snap = frozen(rows)
    attempts = list(snap.attempts.values())
    events = list(snap.selected.values())
    rng.shuffle(attempts)
    rng.shuffle(events)
    replay = Snapshot(snap.contest, snap.epoch, attempts + attempts, events + events)
    assert replay == snap
    assert score(snap) == score(replay)
    sim = simulate(replay, *batch(snap, {}))
    assert sim.original.entries == sim.trial.entries
    assert sim.original.pairs == sim.trial.pairs
    assert sim.impact.changed_scores == sim.impact.changed_ranks == 0
    assert not sim.impact.changed_verdicts and not sim.impact.direct and not sim.impact.indirect


@settings(max_examples=80, derandomize=True, deadline=None)
@given(st.lists(st.tuples(st.integers(1, 10 * MIN), st.sampled_from([AC, WA])), max_size=40))
def test_later_attempts_never_add_solves(extra: list[tuple[int, Verdict]]) -> None:
    start: list[Row] = [("p", "C", 1, WA), ("p", "C", MIN, AC)]
    later: list[Row] = [("p", "C", t + MIN, v) for t, v in extra]
    original = score(frozen(start))
    extended = score(frozen(start + later))
    assert original.entries == extended.entries
    assert original.pairs == extended.pairs
