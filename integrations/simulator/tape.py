"""Contest source and transport. All clocks are seconds from a virtual epoch."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import exp
from random import Random

from packages.domain.traces import Overlap, compare

SCENARIOS = (
    "healthy",
    "hard",
    "checker",
    "overlap",
    "ambiguous",
    "slow",
    "duplicate",
    "flood",
    "spam",
    "correction",
    "outage",
    "recovery",
)
COMBINED = ("checker+slow", "checker+duplicate", "flood+outage")
SPEEDS = (1, 5, 10, 30, 60)


@dataclass(frozen=True, slots=True)
class Config:
    seed: int = 41
    participants: int = 40
    problems: int = 3
    minutes: int = 60
    attempts: int = 8

    def __post_init__(self) -> None:
        if (
            min(self.participants, self.attempts) < 1
            or not 3 <= self.problems <= 26
            or self.minutes < 10
        ):
            raise ValueError(
                "Expected positive population and activity, 3-26 problems and >=10 minutes"
            )

    @property
    def scope(self) -> str:
        return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: self.problems]

    @property
    def end(self) -> int:
        return self.minutes * 60

    @property
    def contest(self) -> str:
        return f"virtual-{self.seed}"

    @property
    def members(self) -> list[str]:
        return [f"u{i:05}" for i in range(self.participants)]


@dataclass(frozen=True, slots=True)
class Event:
    contest: str
    id: str
    kind: str
    attempt: str
    person: str
    problem: str
    submitted: float
    occurred: float
    arrived: float
    statement: int = 1
    revision: int = 0
    verdict: str = ""
    queue: float = 0
    latency: float = 0
    detail: str = ""


@dataclass(slots=True)
class Tape:
    config: Config
    documents: dict[str, str]
    events: list[Event]


type LabelSink = Callable[[str, str, int, int, list[str]], None]


def generate(
    c: Config = Config(), scenario: str = "healthy", label: LabelSink | None = None
) -> Tape:
    if scenario not in SCENARIOS + COMBINED:
        raise ValueError("Unsupported exercise")
    faults = scenario.split("+")
    skill, traffic, outcome, transport, judge, complaint, inject = [
        Random(f"v1:{c.seed}:{x}") for x in range(7)
    ]
    start, stop = c.end // 3, c.end * (4 if "checker" in faults else 3) // 5
    affected: dict[str, list[str]] = {f: [] for f in faults}
    docs = {
        f"{p}-1": f"Problem {p}: submit a solution satisfying the examples." for p in c.scope
    }
    docs["C-1"] = "Pulse on every occurrence of 101 including overlaps, starting empty."
    docs["C-2"] = (
        "Detect occurrences of 101."
        if "ambiguous" in faults
        else docs["C-1"] + " Count shared bits."
    )
    docs["rules"] = (
        "One solve per problem. Twenty minutes per prior wrong answer on solved problems."
    )
    witness = compare("10101", "00100", statement_version="C-2", policy=Overlap.REQUIRED)
    events: list[Event] = []
    # Draw the schedule independently of results so related exercises share arrival opportunities.
    schedule: list[tuple[float, str, float]] = []
    for user in c.members:
        ability = skill.gauss(0, 0.72)
        count = max(1, round(traffic.lognormvariate(-0.125, 0.5) * c.attempts))
        for _ in range(count):
            x = traffic.random()
            t = (
                traffic.betavariate(2, 12)
                if x < 0.16
                else traffic.betavariate(16, 2)
                if x < 0.30
                else traffic.random()
            )
            schedule.append((round(t * (c.end - 0.01), 3), user, ability))
    failed: dict[tuple[str, str], int] = {}
    solved: set[tuple[str, str]] = set()
    previous: dict[str, str] = {}
    for i, (t, user, ability) in enumerate(sorted(schedule)):
        last = previous.get(user)
        weights = [
            (0.35 if (user, p) in solved else 1.0)
            + (1.2 if last == p and (user, p) not in solved else 0)
            for p in c.scope
        ]
        p = traffic.choices(c.scope, weights)[0]
        previous[user] = p
        pair = (user, p)
        aid = f"a{i:07}"
        v = 2 if p == "C" and t >= start else 1

        def arrival(at: float) -> float:
            return round(
                at
                + transport.expovariate(1.3)
                + (transport.uniform(32, 95) if transport.random() < 0.004 else 0),
                3,
            )

        e = Event(c.contest, aid, "submission", aid, user, p, t, t, arrival(t), v)
        events.append(e)
        active = start <= t < stop
        on = active and p == "C"
        difficulty = (ord(p) - 65) * 0.22 + (3 if "hard" in faults and p == "C" else 0)
        odds = ability + 0.36 - difficulty + 0.31 * min(4, failed.get(pair, 0))
        ac = outcome.random() < 1 / (1 + exp(-odds))
        explanation = ""
        if on:
            for fault in faults:
                if (
                    fault in ("checker", "recovery", "overlap", "ambiguous")
                    and ac
                    and inject.random() < (0.55 if fault == "ambiguous" else 0.93)
                ):
                    ac = False
                    affected[fault].append(aid)
                    if fault == "overlap":
                        explanation = f"{witness.bits} expected {witness.expected}, observed {witness.observed}, first mismatch at clock {witness.first_divergence}"
                    if fault == "ambiguous":
                        explanation = "Participant used non-overlapping matches."
        if ac:
            solved.add(pair)
        else:
            failed[pair] = failed.get(pair, 0) + 1
        q = judge.expovariate(2)
        if active and "slow" in faults:
            affected["slow"].append(aid)
            q += 10 + 45 * (t - start) / (stop - start)
        if active and "outage" in faults and inject.random() < 0.52:
            affected["outage"].append(aid)
            q += stop - t + inject.uniform(1, 40)
        q = round(q, 3)
        latency = round(judge.lognormvariate(-0.2, 0.55), 3)
        when = round(t + latency + q, 3)
        verdict = replace(
            e,
            id=aid + "v1",
            kind="verdict",
            occurred=when,
            arrived=arrival(when),
            revision=1,
            verdict="AC" if ac else "WA",
            queue=q,
            latency=latency,
            detail=explanation,
        )
        events.append(verdict)
        if on and "correction" in faults and not affected["correction"]:
            affected["correction"].append(aid)
            events.append(
                replace(
                    verdict,
                    id=aid + "v2",
                    revision=2,
                    occurred=stop,
                    arrived=arrival(stop),
                    verdict="WA" if ac else "AC",
                )
            )
        if active and "duplicate" in faults and t < start + 120:
            affected["duplicate"].append(aid)
            events.extend(
                replace(verdict, arrived=round(verdict.arrived + d, 3)) for d in (2, 4)
            )
        count = 0
        if complaint.random() < (0.003 if ac else 0.035):
            count = 1 + int(complaint.random() < 0.08)
        if on and "flood" in faults and inject.random() < 0.85:
            count = 2
            affected["flood"].append(aid)
        if on and "ambiguous" in faults and explanation:
            count = 2
        if on and "spam" in faults and not affected["spam"]:
            count = 32
            affected["spam"].append(aid)
        for k in range(count):
            at = round(when + complaint.uniform(1, 25) + k * 2, 3)
            events.append(
                replace(
                    e,
                    kind="complaint",
                    id=f"{aid}c{k}",
                    occurred=at,
                    arrived=arrival(at),
                    detail="Please clarify overlapping matches."
                    if explanation
                    else f"Please check the verdict on {p}.",
                )
            )
    if label:
        for fault, ids in affected.items():
            if fault not in ("healthy", "hard"):
                label(
                    fault,
                    "*" if fault in ("outage", "duplicate", "slow") else "C",
                    start,
                    start + 120 if fault == "duplicate" else stop,
                    ids,
                )
    return Tape(c, docs, events)


class Clock:
    def __init__(self, events: list[Event], *, event_time: bool = False) -> None:
        self.key: Callable[[Event], float] = (
            (lambda e: e.occurred) if event_time else (lambda e: e.arrived)
        )
        self.events = sorted(events, key=lambda e: (self.key(e), e.id))
        self.speed = 1
        self.restart()

    def restart(self) -> None:
        self.position = 0
        self.now = 0.0
        self.running = False

    def start(self, speed: int = 1) -> None:
        if speed not in SPEEDS:
            raise ValueError("Invalid speed")
        self.speed = speed
        self.running = True

    def pause(self) -> None:
        self.running = False

    def resume(self) -> None:
        self.start(self.speed)

    def step(self) -> list[Event]:
        if self.position >= len(self.events):
            return []
        event = self.events[self.position]
        self.position += 1
        self.now = self.key(event)
        return [event]

    def advance(self, seconds: float) -> list[Event]:
        if seconds < 0:
            raise ValueError("Negative elapsed time")
        if not self.running:
            return []
        self.now += seconds * self.speed
        begin = self.position
        while (
            self.position < len(self.events)
            and self.key(self.events[self.position]) <= self.now
        ):
            self.position += 1
        if self.position == len(self.events):
            self.pause()
        return self.events[begin : self.position]
