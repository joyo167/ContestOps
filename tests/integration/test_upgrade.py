from pathlib import Path

import psycopg
from psycopg_pool import ConnectionPool

from apps.api.repository import Repository
from database.migrate import SQL, migrate
from database.seeds.demo import seed
from scripts.prepare import prepare


def test_populated_phase_two_copy(isolated: str, tmp_path: Path) -> None:
    for name in ("001_evidence.sql", "002_bind_evidence.sql"):
        (tmp_path / name).write_bytes((SQL / name).read_bytes())
    with psycopg.connect(isolated, autocommit=True) as db:
        migrate(db, tmp_path)
        seed(db)
        with ConnectionPool(
            isolated, min_size=1, open=False, kwargs={"autocommit": True}
        ) as pool:
            repo = Repository(pool)
            prepare(repo)
            original = repo.freeze(repo.contest("synthetic-1"))
            runs = db.execute("SELECT * FROM runs ORDER BY contest,proposal").fetchall()
            assert len(runs) == 2
            assert migrate(db) == [
                "003_operations.sql",
                "004_review_integrity.sql",
                "005_monitor.sql",
                "006_routing.sql",
            ]
            assert not migrate(db)
            assert repo.freeze(repo.contest("synthetic-1")).id == original.id
            assert db.execute("SELECT * FROM runs ORDER BY contest,proposal").fetchall() == runs
