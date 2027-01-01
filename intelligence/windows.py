"""Point-in-time projection. A future delivery cannot enter an earlier feature row."""

from collections import defaultdict
from dataclasses import dataclass, replace
from math import ceil
from statistics import median

from integrations.simulator.tape import Config, Event

WIDTH = 120
GRACE = 30


@dataclass(frozen=True, slots=True)
class Window:
    contest: str
    problem: str
    start: int
    available: float
    total: int
    settled: int
    wa: int
    reports: int = 0
    reporters: int = 0
    people: int = 0
    latency: float | None = None
    p95: float | None = None
    queue: float | None = None
    duplicates: int = 0
    refs: tuple[str, ...] = ()
    history: int = 0
    historical_wa: int = 0
    peers: int = 0
    version: int = 1
    final: bool = True

    @property
    def rate(self) -> float | None:
        return self.wa / self.settled if self.settled else None

    @property
    def baseline(self) -> float | None:
        return self.historical_wa / self.history if self.history else None

    @property
    def pending(self) -> int:
        return self.total - self.settled

    def metrics(self) -> dict[str, float | None]:
        return dict(
            accepted=self.settled - self.wa,
            pending=self.pending,
            acceptance=1 - self.rate if self.rate is not None else None,
            wrong=self.rate,
            baseline=self.baseline,
            change_pp=100 * (self.rate - self.baseline)
            if self.rate is not None and self.baseline is not None
            else None,
            complaint_rate=self.reports / self.total if self.total else None,
            age=self.start + WIDTH,
        )


def summarize(
    contest: str, p: str, start: int, at: float, batch: list[Event], final: bool = True
) -> Window:
    # A verdict arriving first waits for its submission and all earlier revisions.
    submissions = {x.attempt: x for x in batch if x.kind == "submission"}
    selected: dict[str, Event] = {}
    reports: list[Event] = []
    seen: set[str] = set()
    duplicates = 0
    for e in sorted(batch, key=lambda x: x.revision):
        if e.id in seen:
            duplicates += 1
            continue
        seen.add(e.id)
        if e.attempt not in submissions:
            continue
        if e.kind == "complaint":
            reports.append(e)
        if (
            e.kind == "verdict"
            and e.revision == selected.get(e.attempt, submissions[e.attempt]).revision + 1
        ):
            selected[e.attempt] = e
    values = selected.values()
    latency = sorted(x.latency for x in values)
    return Window(
        contest,
        p,
        start,
        at,
        len(submissions),
        len(selected),
        sum(x.verdict == "WA" for x in values),
        len(reports),
        len({x.person for x in reports}),
        len({x.person for x in submissions.values()}),
        median(latency) if latency else None,
        latency[ceil(0.95 * len(latency)) - 1] if latency else None,
        median(x.queue for x in values) if selected else None,
        duplicates,
        tuple(sorted(seen)),
        final=final,
    )


def aggregate(c: Config, arrivals: list[Event]) -> list[Window]:
    """Consume validated source deliveries (including identical retries) in arrival order."""
    groups: dict[tuple[int, str], list[Event]] = defaultdict(list)
    changes: list[Window] = []
    position = 0
    last = ceil(c.end / WIDTH) * WIDTH
    end = max(last + GRACE, arrivals[-1].arrived if arrivals else 0)
    for close in range(WIDTH, ceil((end - GRACE) / WIDTH) * WIDTH + 1, WIDTH):
        at = close + GRACE
        dirty = {(close - WIDTH, p) for p in c.scope} if close <= last else set()
        while position < len(arrivals) and arrivals[position].arrived <= at:
            e = arrivals[position]
            key = (int(e.submitted // WIDTH) * WIDTH, e.problem)
            groups[key].append(e)
            if key[0] + WIDTH <= close:
                dirty.add(key)
            position += 1
        for start, p in sorted(dirty):
            changes.append(summarize(c.contest, p, start, at, groups[start, p]))
    return changes


def features(changes: list[Window]) -> list[Window]:
    """Republish affected baselines and simultaneous deviations on the same watermark."""
    from itertools import groupby

    known: dict[tuple[int, str], Window] = {}
    output: list[Window] = []
    for at, group in groupby(changes, key=lambda x: x.available):
        incoming = {(w.start, w.problem): w for w in group}
        current = known | incoming
        candidates: dict[tuple[int, str], Window] = {}
        counts: dict[int, int] = defaultdict(int)
        for (s, p), w in current.items():
            prev = [current[a, p] for a in range(s - 5 * WIDTH, s, WIDTH) if (a, p) in current]
            row = replace(
                w, history=sum(x.settled for x in prev), historical_wa=sum(x.wa for x in prev)
            )
            candidates[s, p] = row
            if (
                row.rate is not None
                and row.baseline is not None
                and row.rate >= row.baseline + 0.25
            ):
                counts[s] += 1
        for key, w in candidates.items():
            old = known.get(key)
            row = replace(w, peers=counts[w.start])
            if old and replace(row, available=old.available, version=old.version) == old:
                continue
            known[key] = replace(row, available=at, version=old.version + 1 if old else 1)
            output.append(known[key])
    return output
