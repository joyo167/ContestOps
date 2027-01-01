"""Portable sparse linear inference. Reads only checksummed local JSON, never Python objects."""

import hashlib
import json
import math
import os
import re
from collections import Counter
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
from time import perf_counter
from typing import Any, Protocol

ROOT = Path(__file__).resolve().parents[2] / "artifacts" / "routing"
LABELS = ("Access", "Execution", "Other", "Standings", "Statement", "Verdict")
type Data = dict[str, Any]
KEYWORDS = {
    "Access": "login register registered registration permission access sign account locked credentials invite",
    "Execution": "pending queue compiler compile compilation worker running delay stuck timeout server execution processing",
    "Other": "hint certificate prizes schedule editorial lunch break tips",
    "Standings": "rank penalty standings scoreboard leaderboard points score ranking",
    "Statement": "example statement clarify clarification constraints overlapping overlap interpretation sample specification",
    "Verdict": "wa tle wrong verdict checker rejected rejects mismatch judge grader",
}
COMMON = set(
    "a an the for is my me and i it in of to we you on not but with do does this that what how can why got please same from again after no".split()
)


class Router(Protocol):
    def predict(self, text: str) -> Data: ...


def tokens(text: str) -> list[str]:
    return re.findall(r"(?u)\b\w\w+\b", text.lower())


def features(text: str, spec: Data) -> dict[str, float]:
    if spec["kind"] == "char":
        chars = re.sub(r"\s\s+", " ", text.lower())
        seq = [chars[i : i + n] for n in range(3, 6) for i in range(len(chars) - n + 1)]
    else:
        seq = tokens(text)
        if spec["max_n"] == 2:
            seq += [" ".join(pair) for pair in pairwise(seq)]
    vocab = spec["vocab"]
    counts = Counter(t for t in seq if t in vocab)
    if spec["idf"] is None:
        return dict(counts)
    weighted = {
        t: (1 + math.log(n) if spec["sublinear"] else n) * spec["idf"][vocab[t]]
        for t, n in counts.items()
    }
    norm = math.sqrt(sum(x * x for x in weighted.values())) or 1
    return {t: v / norm for t, v in weighted.items()}


def softmax(values: list[float], temperature: float) -> list[float]:
    high = max(values)
    scaled = [math.exp((x - high) / temperature) for x in values]
    return [x / sum(scaled) for x in scaled]


def raw(model: Data, text: str) -> tuple[list[float], list[tuple[str, list[float]]]]:
    terms = set(tokens(text))
    if model["name"] == "rules":
        hits = [(w, [float(w in KEYWORDS[c].split()) for c in LABELS]) for w in sorted(terms)]
        scores = [sum(x[i] for _, x in hits) for i in range(6)]
        if not any(scores):
            scores[2] = 1
        return scores, hits
    scores = list(model["bias"])
    effects = []
    for spec in model["parts"]:
        for token, x in features(text, spec).items():
            pos = spec["offset"] + spec["vocab"][token]
            delta = [x * row[pos] for row in model["weights"]]
            for i, v in enumerate(delta):
                scores[i] += v
            effects.append((token if spec["kind"] == "word" else "fragment " + token, delta))
    return scores, effects


def failure(status: str = "Unavailable") -> Data:
    return dict(
        category=None,
        score=None,
        alternatives=[],
        features=[],
        status=status,
        manual=True,
        kind="none",
        version=None,
        model=None,
        ms=0.0,
    )


class LocalRouter:
    def __init__(self, model: Data, version: str):
        self.model = model
        self.version = version

    def predict(self, text: str) -> Data:
        start = perf_counter()
        model = self.model
        words = set(tokens(text)) - COMMON
        scores, effects = raw(model, text)
        available = any(t in words and any(row) for t, row in effects)
        if len(words) < 2 or not available:
            return failure("Insufficient") | dict(
                version=self.version, model=model["name"], ms=(perf_counter() - start) * 1000
            )
        calibrated = model["kind"] == "probability"
        values = softmax(scores, model["temperature"]) if calibrated else scores
        top, second, third = sorted(range(6), key=lambda i: -values[i])[:3]
        signals = sorted(
            ((v[top] - v[second], t) for t, v in effects if v[top] > v[second]), reverse=True
        )
        ambiguous = len(
            [c for c in LABELS if words.intersection(KEYWORDS[c].split())]
        ) > 1 or bool(re.search(r"\b(unsure|maybe|either|not sure)\b", text.lower()))
        valid = calibrated and not ambiguous and values[top] - values[second] >= 0.15
        manual = not valid or values[top] < model["threshold"]
        return dict(
            version=self.version,
            model=model["name"],
            category=LABELS[top],
            score=values[top],
            kind=model["kind"],
            alternatives=[dict(category=LABELS[i], score=values[i]) for i in (second, third)],
            features=[dict(term=t, contribution=x) for x, t in signals[:5]],
            status="Ambiguous" if ambiguous else "Review" if manual else "Suggested",
            manual=manual,
            ms=(perf_counter() - start) * 1000,
        )


def checksum(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


@lru_cache(maxsize=2)
def decode(blob: bytes) -> Data:
    data: Data = json.loads(blob)
    if (
        data["format"] != 1
        or tuple(data["labels"]) != LABELS
        or data["selected"] not in data["models"]
    ):
        raise ValueError("Incompatible routing model")
    return data


def verified(version: str, root: Path) -> Data:
    if not re.fullmatch("[0-9a-f]{64}", version):
        raise ValueError("Invalid version")
    blob = (root / (version + ".json")).read_bytes()
    if checksum(blob) != version:
        raise ValueError("Artifact checksum mismatch")
    return decode(blob)


def activate(version: str, root: Path = ROOT) -> None:
    verified(version, root)
    path = root / "active.json"
    old = json.loads(path.read_text())["current"] if path.exists() else None
    if old == version:
        return
    temp = root / "active.tmp"
    temp.write_text(json.dumps(dict(current=version, previous=old)))
    temp.replace(path)


def rollback(root: Path = ROOT) -> None:
    activate(json.loads((root / "active.json").read_text())["previous"] or "", root)


def registry(root: Path = ROOT) -> tuple[str, Data]:
    if os.getenv("CONTESTOPS_ML_DISABLED") == "1":
        return "", {}
    try:
        version = json.loads((root / "active.json").read_text())["current"]
        return version, verified(version, root)
    except (OSError, ValueError, KeyError, TypeError):
        return "", {}


def infer(text: str, name: str | None = None) -> Data:
    version, bundle = registry()
    if not bundle:
        return failure()
    try:
        router: Router = LocalRouter(bundle["models"][name or bundle["selected"]], version)
        return router.predict(text)
    except (ArithmeticError, TypeError, KeyError, ValueError, IndexError):
        return failure()
