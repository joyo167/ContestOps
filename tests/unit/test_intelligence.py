import json
import os
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from integrations.simulator.preview import preview
from integrations.simulator.tape import COMBINED, SCENARIOS, Clock, Config, Event, generate
from intelligence.detectors import METHODS, detect, reference, scan
from intelligence.evaluation.study import PARTITIONS, Fault, match, trial
from intelligence.portfolio import group
from intelligence.quality import clean, export, manifest
from intelligence.windows import aggregate, features, summarize


@pytest.mark.parametrize("case", SCENARIOS + COMBINED)
def test_seeded(case: str) -> None:
    t = generate(Config(), case)
    assert t == generate(Config(), case)
    q = clean(t)
    assert not q.quarantine and not q.incomplete
    assert len(q.accepted) + len(q.duplicates) == len(t.events)
    assert bool(q.duplicates) == ("duplicate" in case)
    assert not any("fault" in asdict(e) or "scenario" in asdict(e) for e in t.events)
    if case == "overlap":
        assert any("clock 5" in e.detail for e in t.events)
    if case == "spam":
        alerts = features(aggregate(t.config, Clock(t.events).events))
        assert detect(alerts, "complaints") and not detect(alerts, "reporters")
    if case == "hard":
        assert not detect(features(aggregate(t.config, Clock(t.events).events)))


def test_hash_and_manifest(tmp_path: Path) -> None:
    export(generate(), tmp_path)
    assert (
        json.loads((tmp_path / "manifest.json").read_text())
        == json.loads(Path("fixtures/seed41.json").read_text())
        == manifest(generate())
    )
    assert not (tmp_path / "truth.json").exists()
    code = "from integrations.simulator.tape import *;from intelligence.quality import *;from intelligence.windows import *;from intelligence.detectors import *;t=generate(Config(participants=260),'checker+duplicate');print(manifest(t),detect(features(aggregate(t.config,Clock(t.events).events)),'duplicates'))"
    runs = [
        subprocess.check_output(
            [sys.executable, "-c", code], env=dict(os.environ, PYTHONHASHSEED=str(x))
        )
        for x in (1, 95)
    ]
    assert runs[0] == runs[1]


def test_clock() -> None:
    events = generate(Config(), "duplicate").events
    c = Clock(events)
    ordered = Clock(events, event_time=True)
    assert c.events != ordered.events
    assert c.advance(1) == []
    c.start(60)
    first = c.advance(10)
    c.pause()
    assert c.advance(10) == []
    next_one = c.step()
    c.resume()
    assert first + next_one + c.advance(70) == c.events
    c.restart()
    assert c.now == 0 and c.step() == first[:1]


def test_late_correction() -> None:
    t = generate(Config(), "correction")
    old, _ = preview(t, 1700, 2050)
    with pytest.raises(ValueError, match="Stale"):
        preview(t, 1700, 3000, old)
    v = next(e for e in t.events if e.revision == 2)
    w = features(aggregate(t.config, Clock(t.events).events))
    rows = [x for x in w if x.start <= v.submitted < x.start + 120 and x.problem == v.problem]
    assert rows[0].settled == rows[-1].settled and rows[-1].version > 1
    assert rows[0].wa != rows[-1].wa and rows[-1].available >= v.arrived
    assert v.id not in rows[0].refs and v.id in rows[-1].refs


@pytest.mark.parametrize(
    "key,value",
    [
        ("id", ""),
        ("arrived", None),
        ("occurred", float("nan")),
        ("arrived", 0),
        ("latency", -1),
        ("verdict", "?"),
        ("contest", "unknown"),
        ("attempt", "foreign"),
        ("problem", "Z"),
        ("statement", 100),
        ("person", "stranger"),
        ("revision", 3),
    ],
)
def test_bad(key: str, value: Any) -> None:
    t = generate()
    e = next(x for x in t.events if x.kind == "verdict")
    t.events = [t.events[0], replace(e, **{key: value})]
    q = clean(t)
    assert len(q.quarantine) == 1 and q.incomplete and len(t.events) == 2


def test_conflict() -> None:
    t = generate()
    e = t.events[1]
    t.events.append(replace(e, verdict="AC" if e.verdict == "WA" else "WA"))
    q = clean(t)
    assert e.attempt in q.incomplete and len(q.quarantine) == 2


@given(st.integers(1, 20), st.integers(0, 119))
def test_delivery_property(n: int, second: int) -> None:
    e = Event("v", "id", "submission", "id", "u", "C", second, second, second)
    v = replace(e, id="rev", kind="verdict", verdict="AC", revision=1)
    row = summarize("v", "C", 0, 150, [v, e] * n)
    assert row.total == row.settled == 1 and row.duplicates == 2 * (n - 1)


def test_boundary() -> None:
    e = Event("virtual-41", "a", "submission", "a", "u00000", "A", 120, 120, 270)
    v = replace(e, id="v", kind="verdict", revision=1, verdict="WA", arrived=270.001)
    rows = [x for x in aggregate(Config(), [e, v]) if x.problem == "A"]
    assert rows[0].total == 0 and rows[0].rate is None
    assert rows[1].available == 270 and rows[1].pending == 1 and rows[1].start == 120
    assert rows[2].start == 120 and rows[2].wa == 1 and rows[2].available == 390


def test_example() -> None:
    w = reference()
    assert not detect(w[:-1])
    (a,) = detect(w)
    assert (a.first, a.observed, a.baseline, a.available) == (0.68, 0.76, 0.2, 870)
    assert scan(w, "handbook")[0][-2:] == ["Suspicious", "Confirmed"]
    assert detect([*w, replace(w[-1], wa=0, available=990, version=2)])[-1].state == "Withdrawn"


@pytest.mark.parametrize(
    "history,total,wrong,expected",
    [
        (100, 100, 45, True),
        (100, 100, 44, False),
        (99, 100, 45, False),
        (100, 30, 14, True),
        (100, 29, 29, False),
        (100, 5, 4, False),
        (100, 0, 0, False),
    ],
)
def test_threshold(history: int, total: int, wrong: int, expected: bool) -> None:
    w = reference()
    w[5] = replace(
        w[5], history=history, historical_wa=20, total=total, settled=total, wa=wrong
    )
    w[6] = replace(w[6], wa=23, historical_wa=165)
    assert bool(detect(w)) == expected


def test_recovery() -> None:
    w = reference()
    for i, k in enumerate([45, 40, 0, 0, 50, 50, 50, 50, 50], 7):
        w.append(replace(w[-1], start=i * 120, available=(i + 1) * 120 + 30, wa=k))
    states, signals = scan(w, "handbook")
    assert len(signals) == 2 and states[9:14] == [
        "Recovering",
        "Recovered",
        "Cooldown",
        "Cooldown",
        "Cooldown",
    ]
    assert not detect(w[:5])
    w[6] = replace(w[6], total=0, settled=0, wa=0)
    assert not detect(w[:7])


@pytest.mark.parametrize("method", METHODS)
def test_zero_variance(method: str) -> None:
    rows = [replace(w, wa=0, historical_wa=0) for w in reference()]
    assert not detect(rows, method)


def test_infrastructure() -> None:
    t = generate(Config(participants=200), "slow")
    rows = features(aggregate(t.config, Clock(t.events).events))
    results = detect(rows, "latency")
    assert len({x.problem for x in results}) >= 2
    revisions = group(results)
    assert len({x.key for x in revisions}) == 1
    assert revisions[0].state == "Confirmed" and revisions[-1].state == "Recovered"
    assert [x.version for x in revisions] == list(range(1, len(revisions) + 1))


def test_partition_and_match() -> None:
    codes = sum(PARTITIONS.values(), ())
    assert len(codes) == len(set(codes))
    a = detect(reference())[0]
    f = Fault("one", "checker", "C", 600, 960, [], "inspect")
    score = match([a, replace(a, key="second"), replace(a, key="third", problem="A")], [f])
    assert score["tp"] == 1 and score["fp"] == 2 and score["duplicates"] == 1
    assert match([a], [replace(f, onset=1000)])["fn"] == 1
    assert match([a], [f, replace(f, id="two")])["fn"] == 1
    assert trial(Config(), "spam")["triage"]["tp"] == 1
