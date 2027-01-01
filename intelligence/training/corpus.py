"""Materialize the reviewed source format without generating label-bearing prompts."""

import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

from intelligence.inference.routing import LABELS, ROOT

SEED = 41
VERSION = "complaints-v1"
SOURCE = Path(__file__).with_name("scenarios.txt")
type Row = dict[str, Any]


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def write(name: str, value: object) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / name).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def generate() -> list[Row]:
    order = list(range(20))
    random.Random(SEED).shuffle(order)
    rows: list[Row] = []
    label = ""
    index = 0
    for line in SOURCE.read_text().splitlines():
        if line.startswith("# "):
            label = line[2:]
            index = 0
            continue
        family, *variants = line.split("|")
        assert len(variants) == 5
        contest = f"round-{index:02}"
        partition = order.index(index)
        split = "train" if partition < 14 else "validation" if partition < 17 else "test"
        for text in variants:
            high = bool(
                re.search(
                    r"\b(offline|everyone|all submissions|locked out|outage|cannot enter|crashes|blocked|disappeared|suspended|banned|forbidden)\b",
                    text.lower(),
                )
            )
            rows.append(
                dict(
                    report_id=f"r{len(rows):04}",
                    contest_id=contest + "-a",
                    contest_family=contest,
                    scenario_family=label + "-" + family,
                    language="en",
                    raw_redacted_text=text,
                    event_time=60 + (len(rows) * 211) % 3480,
                    primary_label=label,
                    severity="High"
                    if high
                    else "Low"
                    if label in ("Statement", "Other")
                    else "Medium",
                    annotation_source="AI authored, synthetic",
                    annotation_status="provisional",
                    split=split,
                    dataset_version=VERSION,
                )
            )
        index += 1
    return rows


def audit(rows: list[Row]) -> Row:
    groups: dict[tuple[str, str], str] = {}
    seen = set()
    near = []
    grams: list[set[str]] = []
    for r in rows:
        if set(r) != set(
            "report_id contest_id contest_family scenario_family language raw_redacted_text event_time primary_label severity annotation_source annotation_status split dataset_version".split()
        ) or not all(r.values()):
            raise ValueError("Missing fields")
        if (
            r["primary_label"] not in LABELS
            or r["severity"] not in ("High", "Medium", "Low")
            or r["dataset_version"] != VERSION
            or r["split"] not in ("train", "validation", "test")
            or r["annotation_status"] != "provisional"
            or r["language"] != "en"
            or not 0 < r["event_time"] < 3600
        ):
            raise ValueError("Invalid annotation")
        for k in ("contest_family", "contest_id", "scenario_family"):
            if groups.setdefault((k, r[k]), r["split"]) != r["split"]:
                raise ValueError("Split leak")
        text = " ".join(re.findall(r"\w+", r["raw_redacted_text"].lower()))
        if not text or text in seen:
            raise ValueError("Duplicate or empty text")
        seen.add(text)
        current = {text[j : j + 3] for j in range(len(text) - 2)}
        for j, g in enumerate(grams):
            overlap = 2 * len(current & g) / (len(g) + len(current) or 1)
            if overlap >= 0.78:
                if rows[j]["split"] != r["split"]:
                    raise ValueError("Near duplicate across splits")
                near.append((rows[j]["report_id"], r["report_id"], overlap))
        grams.append(current)
    if (
        len({r["report_id"] for r in rows}) != 600
        or len(rows) != 600
        or set(Counter(r["scenario_family"] for r in rows).values()) != {5}
    ):
        raise ValueError("Bad family size")
    for split, n in (("train", 70), ("validation", 15), ("test", 15)):
        if Counter(r["primary_label"] for r in rows if r["split"] == split) != dict.fromkeys(
            LABELS, n
        ):
            raise ValueError("Bad split")
    return dict(
        hashes={
            s: digest([r for r in rows if r["split"] == s])
            for s in ("train", "validation", "test")
        },
        near=near,
        exact=0,
        missing=0,
        sha=digest(rows),
        assignments={
            r["report_id"]: [r["contest_family"], r["scenario_family"], r["split"]]
            for r in rows
        },
    )


def materialize() -> None:
    rows = generate()
    write("manifest.json", audit(rows))
    for s in ("train", "validation", "test"):
        write(s + ".json", [r for r in rows if r["split"] == s])


def load(name: str) -> list[Row]:
    return list(json.loads((ROOT / (name + ".json")).read_text()))


def validate() -> None:
    rows = sorted(
        load("train") + load("validation") + load("test"), key=lambda x: x["report_id"]
    )
    if rows != generate() or audit(rows) != json.loads((ROOT / "manifest.json").read_text()):
        raise ValueError("Dataset mismatch")
    print("600 synthetic reports, 120 scenarios, 20 contest families", digest(rows))
