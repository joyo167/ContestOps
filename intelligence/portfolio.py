"""Group concurrent screens into a single investigation, using only visible observations."""

from dataclasses import replace

from intelligence.detectors import Signal

BUNDLES = {
    "core": ("handbook", "latency", "pending", "duplicates"),
    "triage": ("handbook", "latency", "pending", "duplicates", "complaints"),
    "fast": ("rolling", "latency", "pending", "duplicates", "complaints"),
}


def group(stream: list[Signal]) -> list[Signal]:
    leaders: dict[tuple[str, str], Signal] = {}
    members: dict[tuple[str, str], dict[str, Signal]] = {}
    out: list[Signal] = []
    for s in sorted(stream, key=lambda x: (x.available, x.key)):
        scope = (s.contest, "*" if s.scope == "infrastructure" else s.problem)
        if scope not in leaders:
            if s.state != "Confirmed":
                continue
            leaders[scope] = s
            members[scope] = {}
            out.append(s)
        leader = leaders[scope]
        active = members[scope]
        active[s.key] = s
        state = (
            "Confirmed"
            if any(x.state == "Confirmed" for x in active.values())
            else "Recovering"
            if any(x.state == "Recovering" for x in active.values())
            else "Recovered"
            if any(x.state == "Recovered" for x in active.values())
            else "Withdrawn"
        )
        updated = replace(
            s if s.key == leader.key else leader,
            state=state,
            version=leader.version,
            available=leader.available,
        )
        if updated != leader:
            leaders[scope] = replace(updated, version=leader.version + 1, available=s.available)
            out.append(leaders[scope])
        if state in ("Recovered", "Withdrawn"):
            del leaders[scope]
    return out
