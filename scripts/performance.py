"""Seeded domain sanity check. Times and allocator peaks use separate runs."""

import gc
import random
import tracemalloc
from datetime import UTC, datetime
from time import perf_counter_ns

from packages.domain.models import (
    Attempt,
    Contest,
    ContestClock,
    EvidenceRef,
    Revision,
    Verdict,
)
from packages.domain.scoring import rank, score_pairs
from packages.domain.simulation import Candidate, Correction, simulate
from packages.domain.snapshot import Snapshot

SEED = 1729


def workload(size: int) -> tuple[Snapshot, Correction, tuple[Candidate, ...]]:
    rng = random.Random(SEED)
    problems = "ABCDEF"
    players = [f"player-{n}" for n in range(size)]
    contest = Contest(
        "synthetic",
        frozenset(players),
        frozenset(problems),
        ContestClock(datetime(2026, 1, 1, tzinfo=UTC)),
    )
    attempts: list[Attempt] = []
    revisions = []
    for player in players:
        for _ in range(8):
            sid = str(len(attempts))
            attempts.append(
                Attempt(
                    contest.id, sid, player, rng.choice(problems), rng.randrange(7_200_000_000)
                )
            )
            revisions.append(
                Revision(
                    EvidenceRef(contest.id, sid, 1, "event-" + sid),
                    rng.choice((Verdict.AC, Verdict.WA)),
                )
            )
    snap = Snapshot(contest, 1, attempts, revisions)
    scope = Correction(contest.id, "C", snap.id, "trial-1")
    batch = tuple(
        Candidate(scope, snap.selected[a.id].ref, rng.choice((Verdict.AC, Verdict.WA)))
        for a in attempts
        if a.problem == scope.problem
    )
    return snap, scope, batch


def run(size: int) -> None:
    snap, scope, batch = workload(size)
    for trial in range(1, 4):
        gc.collect()
        start = perf_counter_ns()
        pairs = score_pairs(snap)
        scored = perf_counter_ns()
        rows = rank(pairs)
        ranked = perf_counter_ns()
        result = simulate(snap, scope, batch)
        end = perf_counter_ns()
        assert rows == result.original.entries
        print(
            f"{size},{len(snap.attempts)},{len(batch)},{trial},{(scored - start) / 1e6:.3f},{(ranked - scored) / 1e6:.3f},{(end - ranked) / 1e6:.3f}",
            flush=True,
        )
        del result, rows, pairs


def peak(size: int) -> float:
    gc.collect()
    tracemalloc.start()
    snap, scope, batch = workload(size)
    result = simulate(snap, scope, batch)
    _, high = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert result.original.snapshot_id == snap.id
    return high / 2**20


if __name__ == "__main__":
    sizes = (100, 1000, 10000)
    print("participants,attempts,candidates,trial,score_ms,rank_ms,simulation_ms")
    for size in sizes:
        run(size)
    for size in sizes:
        print(
            f"Peak Python allocations including generation ({size} participants): {peak(size):.2f} MiB",
            flush=True,
        )
