"""Evaluate the sealed comparison without fitting or changing its operating policy."""

import json
import random
from collections import Counter
from pathlib import Path

import numpy as np

from intelligence.inference.routing import LABELS, ROOT, Data, LocalRouter, checksum
from intelligence.training.corpus import SEED, digest, load, write
from intelligence.training.fit import metrics, selective, source


def interval(logs: list[Data]) -> list[float]:
    rng = random.Random(SEED)
    groups = sorted({r["family"] for r in logs})
    values = []
    for _ in range(1000):
        counts = Counter(rng.choices(groups, k=len(groups)))
        f1 = []
        for c in LABELS:
            tp = sum(counts[r["family"]] for r in logs if r["actual"] == c == r["guess"])
            den = sum(
                counts[r["family"]] * ((r["actual"] == c) + (r["guess"] == c)) for r in logs
            )
            f1.append(2 * tp / max(den, 1))
        values.append(sum(f1) / len(f1))
    return list(np.percentile(values, [2.5, 97.5]).tolist())


def important(m: Data) -> Data:
    if not m["parts"]:
        return {}
    terms = [
        (i + p["offset"], t if p["kind"] == "word" else "fragment " + t)
        for p in m["parts"]
        for t, i in p["vocab"].items()
    ]
    weights = np.asarray(m["weights"])
    contrast = weights - weights.mean(axis=0)
    return {
        c: [t for _, t in sorted(terms, key=lambda item: -contrast[i, item[0]])[:15]]
        for i, c in enumerate(LABELS)
    }


def evaluate() -> None:
    bundle = json.loads((ROOT / "freeze.json").read_text())
    if (
        digest(bundle) != json.loads((ROOT / "freeze.sha").read_text())
        or source() != bundle["source"]
    ):
        raise ValueError("Freeze changed")
    rows = load("test")
    if digest(rows) != bundle["manifest"]["hashes"]["test"]:
        raise ValueError("Test partition changed")
    challenges = []
    uncertain = []
    selected = bundle["selected"]
    router = LocalRouter(bundle["models"][selected], "offline")
    challenge = Path("fixtures/routing-challenge.txt").read_text()
    bundle["challenge_hash"] = digest(challenge)
    for i, line in enumerate(challenge.splitlines()):
        label, severity, text = line.split("|")
        if label == "?":
            uncertain.append(dict(text=text, **router.predict(text)))
        else:
            if label not in LABELS:
                raise ValueError("Unknown challenge topic")
            challenges.append(
                dict(
                    report_id=f"c{i}",
                    primary_label=label,
                    severity=severity,
                    raw_redacted_text=text,
                    contest_family=f"challenge-{i}",
                )
            )
    write("uncertain.json", uncertain)
    for split, data in (("test", rows), ("challenge", challenges)):
        results = {}
        traces = {}
        for name, m in bundle["models"].items():
            result, logs = metrics(m, data)
            results[name] = result | dict(operating=selective(logs, m["threshold"]))
            traces[name] = logs
        logs = traces[selected]
        if split == "test":
            bundle["interval"] = interval(logs)
        bundle[split] = results
        write(
            split + "-errors.json",
            [
                r | dict(rules=rule["guess"])
                for r, rule in zip(logs, traces["rules"], strict=True)
                if r["wrong"] or rule["wrong"]
            ],
        )
        print(split, selected, results[selected])
    bundle["important"] = {k: important(m) for k, m in bundle["models"].items()}
    blob = json.dumps(bundle, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    version = checksum(blob)
    (ROOT / (version + ".json")).write_bytes(blob)
    write("latest.json", version)
    print("Candidate", version)
