"""Raw tape remains intact. Validation returns a separate, ordered projection."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from integrations.simulator.tape import Event, Tape


@dataclass
class Quality:
    accepted: list[Event]
    quarantine: list[tuple[Event, str]]
    duplicates: list[Event]
    incomplete: list[str]

    def counts(self) -> dict[str, int]:
        return {k: len(v) for k, v in vars(self).items()}


def clean(t: Tape) -> Quality:
    c = t.config
    members = set(c.members)
    q = Quality([], [], [], [])
    seen: dict[str, Event] = {}
    bad: set[str] = set()
    logical: dict[tuple[str, int], str] = {}
    for e in t.events:
        reason = ""
        numbers = (e.arrived, e.occurred, e.submitted, e.queue, e.latency)
        if not e.id or not e.attempt:
            reason = "missing id"
        elif e.contest != c.contest or e.person not in members or e.problem not in set(c.scope):
            reason = "unknown scope"
        elif f"{e.problem}-{e.statement}" not in t.documents:
            reason = "unknown statement"
        elif not all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in numbers):
            reason = "invalid time"
        elif (
            e.submitted >= c.end
            or not e.submitted <= e.occurred <= e.arrived
            or (e.kind == "submission" and e.submitted != e.occurred)
        ):
            reason = "ordering"
        elif e.kind == "verdict":
            if e.verdict not in ("AC", "WA") or type(e.revision) is not int or e.revision < 1:
                reason = "judgment"
            elif e.occurred + 0.001 < e.submitted + e.queue + e.latency:
                reason = "duration"
        elif e.kind not in ("submission", "complaint") or e.revision or e.verdict:
            reason = "unknown event"
        if reason:
            q.quarantine.append((e, reason))
            continue
        if e.id in seen:
            first = seen[e.id]
            if first == replace(e, arrived=first.arrived):
                q.duplicates.append(max(first, e, key=lambda x: x.arrived))
                seen[e.id] = min(first, e, key=lambda x: x.arrived)
            else:
                bad.add(e.id)
                q.quarantine.append((e, "conflicting delivery"))
            continue
        seen[e.id] = e
        if e.kind != "complaint":
            key = (e.attempt, e.revision)
            other = logical.setdefault(key, e.id)
            if other != e.id:
                bad.update((e.id, other))
    sources: dict[str, Event] = {}
    revisions: dict[str, Event] = {}
    for e in sorted(seen.values(), key=lambda x: x.revision):
        if e.id in bad:
            q.quarantine.append((e, "conflict"))
        elif e.kind == "submission":
            sources[e.attempt] = e
            q.accepted.append(e)
        else:
            source = sources.get(e.attempt)
            prev = revisions.get(e.attempt)
            if not source or (
                source.person,
                source.problem,
                source.statement,
                source.submitted,
            ) != (e.person, e.problem, e.statement, e.submitted):
                q.quarantine.append((e, "outside membership"))
            elif e.kind == "verdict" and (
                e.revision != (prev.revision + 1 if prev else 1)
                or (prev and prev.occurred > e.occurred)
            ):
                q.quarantine.append((e, "broken revision chain"))
            else:
                if e.kind == "verdict":
                    revisions[e.attempt] = e
                q.accepted.append(e)
    q.accepted.sort(key=lambda x: (x.arrived, x.id))
    q.incomplete = sorted(sources.keys() - revisions.keys())
    return q


def encode(x: object) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def manifest(t: Tape) -> dict[str, object]:
    h = hashlib.sha256(encode([asdict(t.config), t.documents]).encode())
    for e in t.events:
        h.update((encode(asdict(e)) + "\n").encode())
    return {
        "schema": "contestops-tape/1",
        "contest": t.config.contest,
        "generator": asdict(t.config),
        "unit": "seconds",
        "deliveries": len(t.events),
        "sha256": h.hexdigest(),
    }


def export(t: Tape, path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    docs = path / "documents"
    docs.mkdir(exist_ok=True)
    for name, content in t.documents.items():
        (docs / (name + ".txt")).write_text(content + "\n")
    with (
        (path / "events.jsonl").open("w") as events,
        (path / "complaints.jsonl").open("w") as complaints,
    ):
        for i, e in enumerate(t.events):
            stream = complaints if e.kind == "complaint" else events
            stream.write(encode({"offset": i, **asdict(e)}) + "\n")
    (path / "manifest.json").write_text(encode(manifest(t)) + "\n")
    (path / "membership.json").write_text(
        encode({"participants": t.config.members, "problems": list(t.config.scope)}) + "\n"
    )
    q = clean(t)
    (path / "quality.json").write_text(encode(q.counts()) + "\n")
    (path / "quarantine.jsonl").write_text(
        "".join(encode([asdict(e), r]) + "\n" for e, r in q.quarantine)
    )
