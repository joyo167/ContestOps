"""One process per workload. Only a fresh schema on the isolated test database is used."""

from pathlib import Path
from resource import RUSAGE_SELF, getrusage
from secrets import token_urlsafe
from statistics import median
from subprocess import run
from sys import argv, executable, platform
from time import perf_counter
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from apps.api.main import create_app
from apps.api.store import Store
from database.config import dsn
from database.migrate import migrate
from database.replay import POLICY, Prepared, install
from database.seeds.demo import seed
from integrations.simulator.tape import Clock, Config, generate
from intelligence.detectors import detect
from intelligence.portfolio import group
from intelligence.quality import clean, encode, manifest
from intelligence.windows import aggregate, features
from scripts.accounts import provision


def once(n: int) -> None:
    c = Config(participants=n)
    times: dict[str, float] = {}
    start = perf_counter()

    def mark(name: str) -> None:
        nonlocal start
        times[name] = round(perf_counter() - start, 5)
        start = perf_counter()

    tape = generate(c, "recovery")
    mark("generation")
    audited = clean(tape)
    metadata = manifest(tape)
    mark("quality_manifest")
    clock = Clock(audited.accepted + audited.duplicates)
    clock.start(60)
    events = clock.advance(65)
    assert len(events) == len(tape.events)
    mark("replay")
    changes = aggregate(c, events)
    mark("aggregation")
    rows = features(changes)
    mark("features")
    signals = group([s for m in POLICY for s in detect(rows, m)])
    mark("detection")
    identifier = "perf_" + uuid4().hex
    schema = sql.Identifier(identifier)
    with psycopg.connect(dsn(test=True), autocommit=True) as admin:
        assert admin.execute("SELECT current_database(),current_user").fetchone() == (
            "contestops_test",
            "contestops",
        )
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        try:
            d = make_conninfo(
                dsn(test=True),
                options=f"-c timezone=UTC -c search_path={identifier} -c statement_timeout=60000",
            )
            with psycopg.connect(d, autocommit=True) as db:
                migrate(db)
                seed(db)
                password = token_urlsafe()
                provision(db, {"director": password})
                start = perf_counter()
                with db.transaction():
                    db.execute(
                        "INSERT INTO replay_runs(id,contest,seed,population,elapsed) VALUES('lab','synthetic-1',41,%s,1500)",
                        (n,),
                    )
                    install(
                        Store(db),
                        "lab",
                        Prepared(tape, events, rows, signals, audited.counts(), metadata),
                    )
                mark("persistence")
                db.execute("ANALYZE observations")
                plans: list[str] = []
                for query in [
                    "SELECT arrived FROM observations WHERE run='lab' AND arrived<=1500 ORDER BY arrived DESC,seq DESC LIMIT 1",
                    "SELECT payload FROM observations WHERE run='lab' AND problem='C' AND submitted>=1200 AND submitted<1320",
                ]:
                    plans.extend(
                        r[0]
                        for r in db.execute("EXPLAIN (ANALYZE,BUFFERS) " + query).fetchall()
                    )
                Path(f"artifacts/plan-{n}.txt").write_text("\n".join(plans))
                with TestClient(create_app(d)) as api:
                    assert (
                        api.post(
                            "/api/ops/login",
                            json={"login": "director", "password": password},
                            headers={"Origin": "http://127.0.0.1:5173", "X-CSRF": "login"},
                        ).status_code
                        == 200
                    )
                    samples = []
                    for _ in range(6):
                        start = perf_counter()
                        response = api.get("/api/ops/synthetic-1/monitor")
                        samples.append(perf_counter() - start)
                        assert response.status_code == 200
                    times["api_median"] = round(median(samples[1:]), 5)
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))
    peak = getrusage(RUSAGE_SELF).ru_maxrss / (1048576 if platform == "darwin" else 1024)
    print(
        encode(
            dict(
                population=n,
                events=len(events),
                attempts=sum(e.kind == "submission" for e in events),
                rss_mib=round(peak, 1),
                seconds=times,
            )
        ),
        flush=True,
    )


if __name__ == "__main__":
    Path("artifacts").mkdir(exist_ok=True)
    if len(argv) > 1:
        once(int(argv[1]))
    else:
        for size in (40, 100, 1000, 10000):
            run([executable, "-m", "scripts.measure_monitor", str(size)], check=True)
