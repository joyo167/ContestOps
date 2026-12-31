"""Apply a contiguous, checksummed SQL history under one transaction lock."""

import hashlib
import re
from argparse import ArgumentParser
from pathlib import Path

import psycopg

from database.config import dsn

SQL = Path(__file__).parent / "migrations"


def migrate(
    conn: psycopg.Connection, directory: Path = SQL, *, status: bool = False
) -> list[str]:
    files = sorted(directory.glob("*.sql"))
    if not files or any(
        not re.fullmatch(rf"{i:03}_[a-z0-9_]+\.sql", f.name) for i, f in enumerate(files, 1)
    ):
        raise ValueError("Expected contiguous migrations from 001")
    scripts = [(p.name, p.read_bytes()) for p in files]
    hashes = [(name, hashlib.sha256(content).hexdigest()) for name, content in scripts]
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(704321)")
        exists = conn.execute("SELECT to_regclass('schema_migrations')").fetchone()
        history = (
            conn.execute("SELECT name,digest FROM schema_migrations ORDER BY name").fetchall()
            if exists and exists[0]
            else []
        )
        if hashes[: len(history)] != history:
            raise ValueError("Applied migration modified or missing. Restore the original SQL.")
        pending = scripts[len(history) :]
        if not status:
            conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations(
                name text PRIMARY KEY, digest text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())""")
            for name, content in pending:
                try:
                    conn.execute(content.decode())
                    conn.execute(
                        "INSERT INTO schema_migrations(name,digest) VALUES (%s,%s)",
                        (name, hashlib.sha256(content).hexdigest()),
                    )
                except psycopg.Error as exc:
                    raise RuntimeError(
                        f"Migration {name} failed ({exc.sqlstate}): {exc.diag.message_primary}"
                    ) from exc
        return [name for name, _ in pending]


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    with psycopg.connect(dsn(args.test)) as db:
        names = migrate(db, status=args.status)
    print("Pending" if args.status else "Applied", names or "none")
