"""Render the locked study outcomes, keeping per-family dependence in uncertainty summaries."""

import json
from collections import Counter
from random import Random

from integrations.simulator.tape import SCENARIOS
from intelligence.evaluation.study import PARTITIONS, ROOT
from intelligence.portfolio import BUNDLES


def report() -> str:
    result = json.loads((ROOT / "test-all.json").read_text())
    validation = json.loads((ROOT / "validation-all.json").read_text())
    records = json.loads((ROOT / "test-records.json").read_text())
    selected = json.loads((ROOT / "freeze.json").read_text())["selected"]
    lines = [
        "| Detector | Val F1 | TP | FP | FN | Precision | Recall | F1 | Median s | P95 s | Healthy FP/h | Duplicates | Recovered | Recovery s | Mean ms |",
        "| --- |" + " ---: |" * 14,
    ]
    for name, r in result.items():
        cost = r["ms"] + sum(result[m]["ms"] for m in BUNDLES.get(name, ()))
        vals = [
            name,
            validation[name]["f1"],
            *(
                r[k]
                for k in (
                    "tp",
                    "fp",
                    "fn",
                    "precision",
                    "recall",
                    "f1",
                    "median",
                    "p95",
                    "healthy",
                    "duplicate_rate",
                    "recovered",
                    "recovery",
                )
            ),
            round(cost, 2),
        ]
        lines.append("| " + " | ".join("—" if x is None else str(x) for x in vals) + " |")
    lines.extend(
        [
            "",
            "### Selected policy by exercise",
            "",
            "| Scenario | True positives | False positives | Misses |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for case in SCENARIOS:
        data = [r[selected] for name, _, _, r in records if name == case]
        lines.append(
            "| "
            + case
            + " | "
            + " | ".join(str(sum(x[k] for x in data)) for k in ("tp", "fp", "fn"))
            + " |"
        )
    clusters = []
    for seed in PARTITIONS["test"]:
        counts: Counter[str] = Counter()
        for _, i, _, r in records:
            if seed == i:
                counts.update(r[selected])
        clusters.append(counts)
    rng = Random(41)
    values = []
    for _ in range(2000):
        draw = rng.choices(clusters, k=len(clusters))
        tp, fp, fn = [sum(t[k] for t in draw) for k in ("tp", "fp", "fn")]
        values.append(2 * tp / (2 * tp + fp + fn))
    values.sort()
    lines.extend(
        [
            "",
            f"Resampling five whole test families 2,000 times with seed 41 gives a descriptive 95% percentile interval of {values[49]:.3f} to {values[1949]:.3f} for {selected} F1. With just five independent families this interval is exploratory.",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
