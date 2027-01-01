"""Offline only. Contest families stay together across all variants and populations."""

import json
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median
from sys import argv
from time import perf_counter

from integrations.simulator.tape import SCENARIOS, Clock, Config, generate
from intelligence.detectors import METHODS, Signal, detect
from intelligence.portfolio import BUNDLES, group
from intelligence.quality import clean, encode
from intelligence.windows import aggregate, features

ROOT = Path("artifacts/study")
PARTITIONS = {
    "development": (101, 102),
    "validation": (201, 202, 203),
    "test": (301, 302, 303, 304, 305),
}
CAUSES = {
    "checker": ("Previously passing solutions rejected", "Inspect checker changes"),
    "overlap": ("Reset on match misses shared bit", "Compare trace and statement"),
    "ambiguous": ("Conflicting overlap interpretations", "Clarify statement"),
    "slow": ("Growing queue wait", "Inspect judge capacity"),
    "duplicate": ("Transport redelivery", "Inspect ingestion"),
    "flood": ("Many related reports", "Group and investigate"),
    "spam": ("One repeated reporter", "Inspect provenance"),
    "correction": ("Source judgment replaced", "Invalidate earlier preview"),
    "outage": ("Deferred worker results", "Check worker liveness"),
    "recovery": ("Transient checker regression", "Monitor normalization"),
}


@dataclass
class Fault:
    id: str
    cause: str
    scope: str
    onset: int
    recovery: int
    attempts: list[str]
    response: str


def ledger(items: list[Fault]) -> object:
    return [asdict(f) for f in items]


def match(alerts: list[Signal], truth: list[Fault]) -> dict[str, int]:
    # Chronological greedy, earliest onset then stable id. A match consumes both sides.
    used: set[str] = set()
    tp = fp = duplicates = 0
    delays: list[int] = []
    recoveries: list[int] = []
    first: dict[str, Signal] = {}
    for x in alerts:
        if x.state == "Confirmed":
            first.setdefault(x.key, x)
    for a in sorted(first.values(), key=lambda x: (x.available, x.key)):
        possible = sorted(
            (
                f
                for f in truth
                if f.scope == ("*" if a.scope == "infrastructure" else a.problem)
                and a.start < f.recovery
                and a.end > f.onset
                and f.onset <= a.available <= f.recovery + 150
            ),
            key=lambda f: (f.onset, f.id),
        )
        hit = next((f for f in possible if f.id not in used), None)
        if hit is None:
            fp += 1
            duplicates += int(bool(possible))
            continue
        used.add(hit.id)
        tp += 1
        delays.append(round(a.available - hit.onset))
        recovered = next(
            (
                x
                for x in alerts
                if x.key == a.key and x.state == "Recovered" and x.available >= hit.recovery
            ),
            None,
        )
        if recovered:
            recoveries.append(round(recovered.available - hit.recovery))
    return {
        "tp": tp,
        "fp": fp,
        "fn": len(truth) - tp,
        "duplicates": duplicates,
        **{f"d{i}": v for i, v in enumerate(delays)},
        **{f"r{i}": v for i, v in enumerate(recoveries)},
    }


def trial(c: Config, case: str, path: Path | None = None) -> dict[str, dict[str, int]]:
    truth: list[Fault] = []

    def record(name: str, p: str, start: int, end: int, ids: list[str]) -> None:
        cause, response = CAUSES[name]
        if ids:
            truth.append(Fault(f"f{len(truth)}", cause, p, start, end, ids, response))

    tape = generate(c, case, record)
    q = clean(tape)
    if q.quarantine or q.incomplete:
        raise ValueError("Incomplete source")
    rows = features(aggregate(c, Clock(q.accepted + q.duplicates).events))
    if path:
        path.mkdir(parents=True, exist_ok=True)
        (path / "truth.json").write_text(encode(ledger(truth)) + "\n")
    streams: dict[str, list[Signal]] = {}
    measurements = {}
    for method in (*METHODS, *BUNDLES):
        start = perf_counter()
        streams[method] = (
            detect(rows, method)
            if method in METHODS
            else group([a for m in BUNDLES[method] for a in streams[m]])
        )
        us = round((perf_counter() - start) * 1e6)
        measurements[method] = dict(**match(streams[method], truth), us=us)
    return measurements


def summarize(
    records: list[tuple[str, int, int, dict[str, dict[str, int]]]],
) -> dict[str, dict[str, object]]:
    results: dict[str, dict[str, object]] = {}
    for m in (*METHODS, *BUNDLES):
        totals: Counter[str] = Counter()
        misses: Counter[str] = Counter()
        false: Counter[str] = Counter()
        delay: list[int] = []
        recovery: list[int] = []
        healthy = hours = 0
        for case, _, _, item in records:
            r = item[m]
            totals.update(r)
            misses[case] += r["fn"]
            false[case] += r["fp"]
            delay.extend(v for k, v in r.items() if k[0] == "d" and k[1:].isdigit())
            recovery.extend(v for k, v in r.items() if k[0] == "r" and k[1:].isdigit())
            if case in ("hard", "healthy"):
                healthy += r["fp"]
                hours += 1
        tp, fp, fn = totals["tp"], totals["fp"], totals["fn"]

        def ratio(a: int, b: int) -> float | None:
            return round(a / b, 4) if b else None

        results[m] = dict(
            tp=tp,
            fp=fp,
            fn=fn,
            precision=ratio(tp, tp + fp),
            recall=ratio(tp, tp + fn),
            f1=ratio(2 * tp, 2 * tp + fp + fn),
            median=median(delay) if delay else None,
            p95=sorted(delay)[ceil(0.95 * len(delay)) - 1] if delay else None,
            recovery=median(recovery) if recovery else None,
            recovered=len(recovery),
            healthy=ratio(healthy, hours),
            duplicate_rate=ratio(totals["duplicates"], tp + fp),
            misses=dict(+misses),
            false=dict(+false),
            ms=round(totals["us"] / 1000 / len(records), 2),
        )
    return results


def study(partition: str) -> None:
    seeds = PARTITIONS[partition]
    ROOT.mkdir(parents=True, exist_ok=True)
    freeze = ROOT / "freeze.json"
    fingerprint = sha256(
        b"".join(
            Path(s).read_bytes()
            for s in (
                "integrations/simulator/tape.py",
                "intelligence/quality.py",
                "intelligence/windows.py",
                "intelligence/detectors.py",
                "intelligence/portfolio.py",
                __file__,
            )
        )
    ).hexdigest()
    if partition == "test" and json.loads(freeze.read_text())["source"] != fingerprint:
        raise ValueError("Freeze validation choices before testing")
    records = []
    for seed in seeds:
        for n in (40, 1000):
            for case in SCENARIOS:
                tag = f"{seed}-{n}-{case}"
                records.append(
                    (case, seed, n, trial(Config(seed, n), case, ROOT / "private" / tag))
                )
        print(partition, seed, flush=True)
    result = summarize(records)
    if partition == "validation":
        best = max(BUNDLES, key=lambda m: float(str(result[m]["f1"])))
        choice = (
            "core"
            if float(str(result[best]["f1"])) - float(str(result["core"]["f1"])) <= 0.02
            else best
        )
        freeze.write_text(
            encode(dict(selected=choice, source=fingerprint, partitions=PARTITIONS)) + "\n"
        )
        print("Selection", choice)
    for name, data in [
        ("all", result),
        ("sparse", summarize([r for r in records if r[2] == 40])),
        ("dense", summarize([r for r in records if r[2] == 1000])),
        ("records", records),
    ]:
        (ROOT / f"{partition}-{name}.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    study(argv[1])
