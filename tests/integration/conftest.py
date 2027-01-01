from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool

from apps.api.main import create_app
from apps.api.repository import Repository
from database.config import dsn
from database.migrate import migrate
from database.seeds.demo import seed
from scripts.prepare import prepare


@pytest.fixture(scope="module")
def isolated() -> Iterator[str]:
    name = "contestops_test_" + uuid4().hex
    schema = sql.Identifier(name)
    with psycopg.connect(dsn(test=True), autocommit=True) as db:
        if db.execute("SELECT current_database(),current_user").fetchone() != (
            "contestops_test",
            "contestops",
        ):
            raise RuntimeError("Refusing non-test database")
        db.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        try:
            yield make_conninfo(
                dsn(test=True),
                options=f"-c timezone=UTC -c search_path={name}",
            )
        finally:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


@pytest.fixture(scope="module")
def repo(isolated: str) -> Iterator[Repository]:
    with psycopg.connect(isolated, autocommit=True) as db:
        expected = [
            "001_evidence.sql",
            "002_bind_evidence.sql",
            "003_operations.sql",
            "004_review_integrity.sql",
            "005_monitor.sql",
            "006_routing.sql",
        ]
        assert migrate(db, status=True) == expected
        assert migrate(db) == expected
        assert not migrate(db)
        seed(db)
        seed(db)
    with ConnectionPool(
        isolated, min_size=1, max_size=3, kwargs={"autocommit": True}, open=False
    ) as pool:
        repository = Repository(pool)
        prepare(repository)
        yield repository


@pytest.fixture(scope="module")
def client(isolated: str, repo: Repository) -> Iterator[TestClient]:
    with TestClient(create_app(isolated)) as client:
        yield client
