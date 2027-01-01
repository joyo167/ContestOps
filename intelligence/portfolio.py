"""Group concurrent screens into a single investigation, using only visible observations."""

from dataclasses import replace
from itertools import groupby

from intelligence.detectors import Signal

BUNDLES = {
    "core": ("handbook", "latency", "pending", "duplicates"),
    "triage": ("handbook", "latency", "pending", "duplicates", "complaints"),
    "fast": ("rolling", "latency", "pending", "duplicates", "complaints"),
}


PRIORITY = ("Confirmed", "Recovering", "Recovered", "Withdrawn")


def group(stream: list[Signal]) -> list[Signal]:
    """Keep ownership after closure so late corrections amend the original investigation."""
    owners: dict[tuple[str, str], tuple[str, str]] = {}
    members: dict[tuple[str, str], dict[str, Signal]] = {}
    active: dict[tuple[str, str], tuple[str, str]] = {}
    versions: dict[tuple[str, str], int] = {}
    out: list[Signal] = []
    ordered = sorted(stream, key=lambda x: (x.available, x.key, x.version))
    for at, batch in groupby(ordered, key=lambda x: x.available):
        dirty: dict[tuple[str, str], tuple[str, str]] = {}
        # Only confirmation opens a group. An open group also receives late
        # findings first visible partway through recovery at this watermark.
        updates = list(batch)
        for s in updates:
            scope = (s.contest, "*" if s.scope == "infrastructure" else s.problem)
            identity = (s.contest, s.key)
            if s.state == "Confirmed":
                active.setdefault(scope, owners.get(identity, identity))
        for s in updates:
            scope = (s.contest, "*" if s.scope == "infrastructure" else s.problem)
            identity = (s.contest, s.key)
            owner = owners.get(identity)
            if owner is None:
                if scope not in active:
                    continue
                owner = owners[identity] = active[scope]
            contributors = members.setdefault(owner, {})
            previous = contributors.get(s.key)
            if previous and (
                s.version < previous.version
                or replace(s, available=previous.available, version=previous.version)
                == previous
            ):
                continue
            contributors[s.key] = s
            dirty[owner] = scope
        # Publish one consistent snapshot per group at each knowledge boundary.
        for owner, scope in dirty.items():
            signals = tuple(members[owner].values())
            lead = min(signals, key=lambda x: PRIORITY.index(x.state))
            if lead.state in ("Recovered", "Withdrawn"):
                if active.get(scope) == owner:
                    del active[scope]
            else:
                active.setdefault(scope, owner)
            versions[owner] = versions.get(owner, 0) + 1
            refs = tuple(dict.fromkeys(r for x in signals for r in x.refs))
            out.append(
                replace(
                    lead,
                    key=owner[1],
                    version=versions[owner],
                    available=at,
                    contributors=signals,
                    refs=refs,
                )
            )
    return out
