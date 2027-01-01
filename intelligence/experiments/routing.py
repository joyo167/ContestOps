"""Descriptive data and comparison charts, separate from model fitting."""

import json
import re
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from intelligence.inference.routing import LABELS, ROOT, tokens, verified
from intelligence.training.corpus import generate, write


def save(name: str) -> None:
    plt.tight_layout()
    plt.savefig(ROOT / (name + ".png"), dpi=130)
    plt.close()


def eda() -> None:
    data = pd.DataFrame(generate())
    data["characters"] = data.raw_redacted_text.str.len()
    data["words"] = data.raw_redacted_text.map(tokens)
    data["tokens"] = data.words.map(len)
    data["noise"] = data.raw_redacted_text.map(lambda t: bool(re.search(r"\d|[?!]|_|\+\+", t)))
    vocab = {}
    summary = {}
    for c, g in data.groupby("primary_label"):
        terms = Counter(t for text in g.words for t in text)
        pairs = Counter(
            " ".join(text[i : i + 2]) for text in g.words for i in range(len(text) - 1)
        )
        vocab[c] = set(terms)
        summary[c] = dict(
            n=len(g),
            families=g.scenario_family.nunique(),
            unique=len(terms),
            diversity=len(terms) / sum(terms.values()),
            words=terms.most_common(15),
            pairs=pairs.most_common(10),
            lengths=g[["characters", "tokens"]].describe().to_dict(),
        )
    write(
        "eda.json",
        dict(
            classes=summary,
            missing=data.isna().sum().to_dict(),
            severity=data.severity.value_counts().to_dict(),
            overlap={a: {b: len(vocab[a] & vocab[b]) for b in LABELS} for a in LABELS},
        ),
    )
    counts = pd.crosstab(data.primary_label, data.split)
    counts.to_csv(ROOT / "counts.csv")
    counts.plot.barh(
        stacked=True, title="Reports by partition", color=["#bb5045", "#354f67", "#c39759"]
    )
    save("balance")
    data.groupby("primary_label").tokens.plot.hist(
        alpha=0.35, bins=range(1, 25), legend=True, title="Token counts by topic"
    )
    save("lengths")
    print(counts)


def report() -> None:
    b = verified(json.loads((ROOT / "latest.json").read_text()), ROOT)
    table = pd.DataFrame(
        [
            {
                "split": split,
                "model": name,
                **{
                    k: r[k]
                    for k in (
                        "accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "weighted",
                        "median_ms",
                        "p95_ms",
                    )
                },
            }
            for split in ("validation", "test", "challenge")
            for name, r in b[split].items()
        ]
    )
    table.to_csv(ROOT / "comparison.csv", index=False)
    print(table.round(4).to_string(index=False))
    table.pivot(index="model", columns="split", values="f1").plot.barh(
        title="Macro F1 by partition"
    )
    save("comparison")
    m = b["selected"]
    mat = b["test"][m]["matrix"]
    plt.figure(figsize=(8, 6))
    plt.imshow(mat, cmap="Blues")
    for i, row in enumerate(mat):
        for j, n in enumerate(row):
            plt.text(j, i, n, ha="center", color="white" if n > 8 else "black")
    plt.xticks(range(6), LABELS, rotation=25)
    plt.yticks(range(6), LABELS)
    plt.xlabel("Predicted topic")
    plt.ylabel("Reported topic")
    save("matrix")
    curve = pd.DataFrame(b["validation"][m]["curve"])
    curve[["threshold", "coverage", "incorrect", "accuracy", "manual"]].plot(
        x="threshold", ylim=(0, 1), title="Validation operating points"
    )
    save("coverage")
