"""Causal statistical screens. No access to the generator's exercise or evaluation labels."""

from dataclasses import dataclass, replace
from itertools import groupby
from math import sqrt
from statistics import median

from intelligence.windows import WIDTH, Window

VERSION = "1.1"
METHODS = (
    "handbook",
    "static",
    "rolling",
    "z",
    "mad",
    "ewma",
    "cusum",
    "complaints",
    "reporters",
    "latency",
    "pending",
    "duplicates",
)
RULES = {
    "handbook": "WA share rose ≥25 points twice against five pooled windows (100 prior, 30 current).",
    "static": "At least 80% WA among 30 or more settled attempts.",
    "rolling": "WA share rose ≥25 points in one eligible window.",
    "z": "WA share exceeds three smoothed binomial standard errors with a 10 point floor.",
    "mad": "WA share exceeds four scaled median absolute deviations with a 15 point floor.",
    "ewma": "Smoothed WA share (weight 0.5) exceeds the reference by 18 points.",
    "cusum": "Positive deviations accumulated beyond 0.40 after a 0.08 allowance.",
    "complaints": "Reports exceed both the historical median by six and three times that median.",
    "reporters": "Distinct reporters exceed both the historical median by four and three times that median.",
    "latency": "Median queue plus processing time exceeds five seconds and three times normal.",
    "pending": "Pending fraction ≥20% with at least three unfinished attempts.",
    "duplicates": "At least five repeated source deliveries in one bucket.",
}
COOLDOWN = 3 * WIDTH


@dataclass(frozen=True)
class Signal:
    key: str
    detector: str
    contest: str
    problem: str
    start: int
    end: int
    available: float
    observed: float
    baseline: float
    threshold: float
    n: int
    history: int
    refs: tuple[str, ...]
    completeness: float
    state: str = "Confirmed"
    version: int = 1
    severity: str = "Medium"
    explanation: str = ""
    algorithm: str = VERSION
    first: float | None = None
    deviation: float = 0
    scope: str = "problem"
    trigger: tuple[Window, ...] = ()
    transition: tuple[Window, ...] = ()
    corrections: tuple[Window, ...] = ()
    contributors: tuple["Signal", ...] = ()


@dataclass
class State:
    smooth: float | None = None
    cumulative: float = 0
    anchor: float | None = None


def criterion(
    method: str, w: Window, prev: list[Window], s: State
) -> tuple[float, float, float] | None:
    if method == "duplicates":
        return float(w.duplicates), 0.0, 5.0
    if method == "pending":
        if w.total < 3:
            return None
        return w.pending / w.total, 0.0, max(0.20, 3 / w.total)
    if method in ("complaints", "reporters", "latency"):
        if len(prev) != 5:
            return None

        def value(x: Window) -> float:
            if method == "latency":
                return (x.queue or 0) + (x.latency or 0)
            return x.reports if method == "complaints" else x.reporters

        usable = [x for x in prev if method != "latency" or x.settled]
        if not usable or (method == "latency" and w.settled < 3):
            return None
        base = median(value(x) for x in usable)
        threshold = (
            max(5.0, base * 3)
            if method == "latency"
            else max(base * 3, base + (6 if method == "complaints" else 4))
        )
        return value(w), base, threshold
    if w.rate is None or w.settled < 30:
        return None
    if method == "static":
        return w.rate, 0.0, 0.8
    if len(prev) != 5 or w.history < 100 or w.baseline is None:
        return None
    b = w.baseline
    if method == "z":
        p = (w.historical_wa + 0.5) / (w.history + 1)
        return w.rate, b, b + max(0.10, 3 * sqrt(p * (1 - p) * (1 / w.history + 1 / w.settled)))
    if method == "mad":
        rates = [x.rate for x in prev if x.rate is not None and x.settled >= 10]
        if len(rates) < 3:
            return None
        b = median(rates)
        return w.rate, b, b + max(0.15, 4 * 1.4826 * median(abs(r - b) for r in rates))
    if method in ("ewma", "cusum"):
        if s.anchor is None:
            s.anchor = b
        b = s.anchor
        if method == "ewma":
            s.smooth = 0.5 * w.rate + 0.5 * (b if s.smooth is None else s.smooth)
            return s.smooth, b, b + 0.18
        s.cumulative = max(0.0, s.cumulative + w.rate - b - 0.08)
        return s.cumulative, 0.0, 0.4
    if method not in ("rolling", "handbook"):
        raise ValueError("Unknown method")
    return w.rate, b, b + 0.25


def scan(rows: list[Window], method: str) -> tuple[list[str], dict[str, Signal]]:
    """One contest/problem at one as-of boundary. Empty windows must be represented."""
    states: list[str] = []
    signals: dict[str, Signal] = {}
    active: Signal | None = None
    suspect: Window | None = None
    normal: Window | None = None
    cooldown = 0
    state = State()
    for i, w in enumerate(rows):
        if not w.final:
            continue
        if i and (
            (w.contest, w.problem) != (rows[0].contest, rows[0].problem)
            or w.start != rows[i - 1].start + WIDTH
        ):
            raise ValueError("Expected contiguous scoped windows")
        ref = suspect if suspect is not None else w
        if method == "handbook" and active:
            sample = ref if w.settled >= 30 and w.rate is not None else None
            score = (
                (w.rate, active.baseline, active.threshold)
                if sample and w.rate is not None
                else None
            )
        elif method == "handbook" and suspect:
            score = (
                (w.rate, float(suspect.baseline or 0), float(suspect.baseline or 0) + 0.25)
                if w.settled >= 30 and w.rate is not None
                else None
            )
        else:
            score = criterion(method, w, rows[max(i - 5, 0) : i], state)
        if score is None:
            suspect = None
            normal = None
            states.append("Insufficient")
            continue
        value, base, threshold = score
        if active and method in ("rolling", "z", "mad", "latency", "complaints", "reporters"):
            base, threshold = active.baseline, active.threshold
        high = value + 1e-12 >= threshold
        if active:
            if method == "cusum":
                high = w.rate is not None and w.rate > float(state.anchor or 0) + 0.08
            if high:
                # Missing samples break adjacency without changing the last published state.
                normal = None
                states.append("Confirmed")
                if signals[active.key].state == "Confirmed":
                    continue
                evidence: tuple[Window, ...] = (w,)
            else:
                states.append("Recovered" if normal else "Recovering")
                evidence = (normal, w) if normal else (w,)
                normal = w
            signals[active.key] = replace(
                active,
                state=states[-1],
                end=w.start + WIDTH,
                available=w.available,
                transition=evidence,
                refs=tuple(r for x in evidence for r in x.refs),
            )
            if states[-1] == "Recovered":
                normal = None
                active = None
                state = State()
                cooldown = w.start + WIDTH + COOLDOWN
            continue
        if not high or w.start < cooldown:
            states.append("Normal" if not high else "Cooldown")
            suspect = None
            continue
        if method == "handbook" and suspect is None:
            states.append("Suspicious")
            suspect = w
            continue
        key = f"{method}-{w.problem}-{ref.start}"
        active = Signal(
            key,
            method,
            w.contest,
            w.problem,
            ref.start,
            w.start + WIDTH,
            w.available,
            value,
            base,
            threshold,
            w.settled
            if method not in ("pending", "complaints", "reporters", "duplicates")
            else w.total,
            ref.history,
            ref.refs + w.refs if suspect else w.refs,
            w.settled / w.total if w.total else 0,
            trigger=(ref, w) if suspect else (w,),
            severity="High" if method in ("handbook", "pending", "latency") else "Medium",
            explanation=RULES[method],
            first=ref.rate if suspect else None,
            deviation=value - base,
            scope="infrastructure"
            if method in ("pending", "latency", "duplicates")
            else "problem",
        )
        states.append("Confirmed")
        signals[key] = active
        suspect = None
    return states, signals


def detect(windows: list[Window], method: str = "handbook") -> list[Signal]:
    """Replay each published version. Retain corrections and withdrawals at knowledge time."""
    by_scope: dict[tuple[str, str], dict[int, Window]] = {}
    emitted: dict[tuple[str, str], Signal] = {}
    output: list[Signal] = []
    for at, updates in groupby(windows, key=lambda w: w.available):
        dirty = set()
        for w in updates:
            if w.final:
                scope = (w.contest, w.problem)
                by_scope.setdefault(scope, {})[w.start] = w
                dirty.add(scope)
        for scope in sorted(dirty):
            _, current = scan(list(by_scope[scope].values()), method)
            for (c, k), previous in list(emitted.items()):
                if (
                    (c, previous.problem) == scope
                    and k not in current
                    and previous.state != "Withdrawn"
                ):
                    # The prior trigger stays inspectable beside the invalidating update.
                    changed = tuple(
                        row
                        for row in by_scope[scope].values()
                        if row.available == at and row.start < previous.end
                    )
                    current[k] = replace(
                        previous,
                        state="Withdrawn",
                        corrections=(),
                        transition=changed,
                        refs=tuple(r for row in changed for r in row.refs),
                    )
            for key, new in current.items():
                old = emitted.get((new.contest, key))
                if old:
                    # Corrections describe the change between snapshots, not the scan state.
                    if (
                        replace(
                            new,
                            available=old.available,
                            version=old.version,
                            refs=old.refs,
                            corrections=old.corrections,
                        )
                        == old
                    ):
                        continue
                    corrected = tuple(
                        row
                        for row in by_scope[scope].values()
                        if row.available == at
                        and row.start < old.end
                        and row not in new.trigger + new.transition
                    )
                    if corrected:
                        new = replace(
                            new,
                            corrections=corrected,
                            refs=new.refs + tuple(r for row in corrected for r in row.refs),
                        )
                revision = replace(new, available=at, version=old.version + 1 if old else 1)
                emitted[new.contest, key] = revision
                output.append(revision)
    return output


def reference() -> list[Window]:
    return [
        Window(
            "reference",
            "C",
            i * 120,
            (i + 1) * 120 + 30,
            n,
            n,
            k,
            history=200 if i >= 5 else i * 40,
            historical_wa=40 if i >= 5 else i * 8,
        )
        for i, (k, n) in enumerate([(8, 40)] * 5 + [(34, 50), (38, 50)])
    ]
