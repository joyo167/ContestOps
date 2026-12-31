import os
from pathlib import Path

from psycopg.conninfo import make_conninfo

ROOT = Path(__file__).resolve().parents[1]


def dsn(test: bool = False) -> str:
    name = "contestops_test" if test else os.getenv("CONTESTOPS_DB", "contestops_dev")
    if name not in {"contestops_dev", "contestops_test"}:
        raise ValueError("Expected isolated ContestOps database")
    ci = os.getenv("GITHUB_ACTIONS") == "true"
    return make_conninfo(
        dbname=name,
        user="contestops",
        hostaddr="127.0.0.1" if ci else "",
        host="127.0.0.1" if ci else str(ROOT / ".cache/postgres"),
        port=55432,
        options="-c timezone=UTC -c statement_timeout=5000",
        connect_timeout=3,
    )
