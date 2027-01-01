"""Prepare replay projections off-transaction and install atomically under a job lease."""

from dataclasses import asdict, dataclass, replace

from psycopg.types.json import Jsonb

from apps.api.store import Store
from integrations.simulator.tape import Clock, Config, Event, Tape, generate
from intelligence.detectors import RULES, VERSION, Signal, detect
from intelligence.portfolio import BUNDLES, group
from intelligence.quality import clean, encode, manifest
from intelligence.windows import Window, aggregate, features

POLICY = BUNDLES["triage"]


@dataclass
class Prepared:
    tape: Tape
    arrivals: list[Event]
    windows: list[Window]
    alerts: list[Signal]
    quality: dict[str, int]
    metadata: dict[str, object]


def build(seed: int, population: int) -> Prepared:
    c = Config(seed, population)
    t = generate(c, "recovery")
    q = clean(t)
    if q.quarantine or q.incomplete:
        raise ValueError("Invalid exercise")
    events = Clock(q.accepted + q.duplicates).events
    rows = features(aggregate(c, events))
    signals = group([s for m in POLICY for s in detect(rows, m)])
    return Prepared(t, events, rows, signals, q.counts(), manifest(t))


def evidence(a: Signal, windows: list[Window]) -> dict[str, object]:
    # Keep the aggregate compact. Each contributor owns its immutable observations.
    summary = asdict(
        replace(a, trigger=(), transition=(), corrections=(), contributors=(), refs=())
    )
    for name in ("trigger", "transition", "corrections", "refs"):
        del summary[name]
    contributors = []
    for member in a.contributors:
        snapshot = asdict(member)
        del snapshot["contributors"], snapshot["refs"]
        buckets = {w.start for w in member.trigger}
        cutoff = max((w.available for w in member.trigger), default=member.available)
        peers = {
            (w.problem, w.start): w
            for w in windows
            if w.start in buckets and w.available <= cutoff
        }
        snapshot["comparison"] = [
            asdict(replace(w, refs=())) | w.metrics() for w in peers.values()
        ]
        for field, rows in (
            ("trigger", member.trigger),
            ("transition", member.transition),
            ("corrections", member.corrections),
        ):
            snapshot[field] = [asdict(w) | w.metrics() for w in rows]
        contributors.append(snapshot)
    return summary | {"contributors": contributors}


def install(s: Store, run: str, data: Prepared) -> None:
    s.execute(
        "INSERT INTO replay_manifests VALUES(%s,%s,%s,%s)",
        run,
        Jsonb(data.metadata),
        Jsonb(data.tape.documents),
        Jsonb(data.quality),
    )
    with s.db.cursor().copy("COPY observations FROM STDIN") as cp:
        for i, e in enumerate(data.arrivals, 1):
            cp.write_row((run, i, e.id, e.problem, e.submitted, e.arrived, encode(asdict(e))))
    with s.db.cursor().copy("COPY feature_windows FROM STDIN") as cp:
        for w in data.windows:
            d = asdict(w)
            refs = d.pop("refs")
            cp.write_row(
                (
                    run,
                    w.problem,
                    w.start,
                    w.version,
                    w.available,
                    encode(d | w.metrics()),
                    list(refs),
                )
            )
    settings = {m: RULES[m] for m in POLICY}
    s.execute(
        "INSERT INTO detector_configs VALUES(%s,%s) ON CONFLICT DO NOTHING",
        VERSION,
        Jsonb(settings),
    )
    s.execute(
        "INSERT INTO detector_executions(run,config,windows) VALUES(%s,%s,%s)",
        run,
        VERSION,
        len(data.windows),
    )
    for a in data.alerts:
        details = evidence(a, data.windows)
        s.execute(
            "INSERT INTO statistical_alerts(run,alert,problem,detector) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            run,
            a.key,
            a.problem,
            a.detector,
        )
        s.execute(
            "INSERT INTO alert_revisions VALUES(%s,%s,%s,%s,%s,%s)",
            run,
            a.key,
            a.version,
            a.available,
            a.state,
            Jsonb(details),
        )
        s.execute(
            "INSERT INTO alert_evidence VALUES(%s,%s,%s,%s)",
            run,
            a.key,
            a.version,
            list(a.refs),
        )
    s.execute("UPDATE replay_runs SET ready=true WHERE id=%s", run)
