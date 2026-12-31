"""Run the synthetic investigation from the repository root with python -m scripts.demo."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from packages.contracts.inputs import parse_candidates, parse_snapshot
from packages.domain.models import ValidationError
from packages.domain.scoring import Board
from packages.domain.simulation import Correction, simulate
from packages.domain.traces import Overlap, compare, minimal_witness


def board_report(board: Board) -> dict[str, Any]:
    evidence = []
    for (player, problem), pair in sorted(board.pairs.items()):
        evidence.append(
            {
                "participant": player,
                "problem": problem,
                "first_ac": pair.first_ac.attempt if pair.first_ac else None,
                "accepted_us": pair.accepted_us,
                "charged": sorted(ref.attempt for ref in pair.charged),
                "penalty": pair.penalty,
            }
        )
    return {
        "standings": [asdict(e) for e in board.entries],
        "evidence": evidence,
        "solved_pairs": board.solved_pairs,
        "proposal": board.proposal_version,
    }


def report() -> dict[str, Any]:
    data = json.loads(
        (Path(__file__).resolve().parents[1] / "fixtures/problem-c.json").read_text()
    )
    snap = parse_snapshot(data["snapshot"])
    scope = Correction(snap.contest.id, data["problem"], snap.id, data["proposal_version"])
    batch = parse_candidates(data["batch"], scope)
    result = simulate(snap, scope, batch)
    impact = result.impact
    try:
        simulate(snap, scope, batch[:-1])
    except ValidationError as exc:
        rejection = [asdict(d) for d in exc.diagnostics]
    else:
        raise AssertionError("incomplete batch produced a board")
    trace = compare(**data["trace"], statement_version="explicit-1", policy=Overlap.REQUIRED)
    ambiguous = compare(
        **data["trace"], statement_version="ambiguous-1", policy=Overlap.UNSPECIFIED
    )
    return {
        "contest": snap.contest.id,
        "snapshot_id": snap.id,
        "attempts": len(snap.attempts),
        "participants": len(snap.contest.participants),
        "problem": scope.problem,
        "original": board_report(result.original),
        "trial": board_report(result.trial),
        "changes": [
            {
                "id": c.original.attempt,
                "original": snap.selected[c.original.attempt].verdict,
                "trial": c.verdict,
                "revision": c.original.revision,
                "source": c.original.source,
            }
            for c in batch
            if c.original.attempt in impact.changed_verdicts
        ],
        "movements": [
            {
                "participant": d.participant,
                "movement": d.movement,
                "penalty_change": d.penalty_change,
                "before": asdict(d.original) if d.original else None,
                "after": asdict(d.trial) if d.trial else None,
            }
            for d in impact.differences
        ],
        "impact": {
            "affected": len(result.affected),
            "changed_verdicts": len(impact.changed_verdicts),
            "changed_scores": impact.changed_scores,
            "changed_ranks": impact.changed_ranks,
            "direct": sorted(impact.direct),
            "indirect": sorted(impact.indirect),
            "entrants": sorted(impact.entrants),
            "departures": sorted(impact.departures),
            "unchanged": sorted(impact.unchanged),
            "top_100_entered": sorted(impact.top_entered),
            "top_100_left": sorted(impact.top_left),
        },
        "trace": asdict(trace),
        "minimal_witness": minimal_witness(trace.pattern),
        "incomplete_rejection": rejection,
        "ambiguous": {
            "statement": ambiguous.statement_version,
            "clarification_required": ambiguous.clarification_required,
            "first_divergence": ambiguous.first_divergence,
        },
    }


def display(data: dict[str, Any]) -> None:
    print(f"PRIVATE SYNTHETIC TRIAL  /  {data['contest']}  /  Problem {data['problem']}")
    print(f"{data['participants']} participants, {data['attempts']} attempts")
    for side in ("original", "trial"):
        board = data[side]
        if side == "trial":
            print(
                "\nSupplied changes:",
                ", ".join(
                    f"{c['id']} {c['original']} -> {c['trial']}" for c in data["changes"]
                ),
            )
        print(f"\n{side.upper()}  /  {board['solved_pairs']} solved pairs")
        for row in board["standings"]:
            print(
                "{rank:>2}. {participant:<12} {solved} solved  {penalty:>3} penalty".format(
                    **row
                )
            )
        print("Evidence (minutes)")
        for e in board["evidence"]:
            print(
                f"  {e['participant']:<6} {e['problem']}  first AC {e['first_ac'] or '-':<3}  charged {','.join(e['charged']) or '-':<4}  penalty {e['penalty']}"
            )
    print("\nRank movement (+ rises)")
    for move in data["movements"]:
        delta = move["movement"]
        print(
            move["participant"],
            f"{delta:+d}" if delta is not None else "board membership changed",
        )
    print(
        "Impact:",
        ", ".join(f"{k}={v}" for k, v in data["impact"].items() if isinstance(v, int)),
    )
    print(
        "\nTrace {pattern} on {bits}: expected {expected}, observed {observed}; first divergent clock {first_divergence}".format(
            **data["trace"]
        )
    )
    print("Windows:", data["trace"]["windows"], " Minimal witness:", data["minimal_witness"])
    print("Incomplete trial rejected:", data["incomplete_rejection"])
    print(
        "Ambiguous statement: clarification required =",
        data["ambiguous"]["clarification_required"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.json:
        print(json.dumps(report(), sort_keys=True, indent=2))
    else:
        display(report())
