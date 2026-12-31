from typing import Any, LiteralString
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

from .repository import Fault

type Record = dict[str, Any]


def uid() -> str:
    return uuid4().hex


def check(ok: object, message: str = "Access denied.", status: int = 403) -> None:
    if not ok:
        raise Fault(
            status,
            {
                401: "authentication_required",
                403: "forbidden",
                404: "not_found",
                409: "conflict",
                422: "invalid_input",
                429: "limited",
            }[status],
            message,
        )


class Store:
    """One checked-out connection. Transaction scope belongs to the caller."""

    def __init__(self, db: psycopg.Connection):
        self.db = db

    def all(self, sql: LiteralString, *args: object) -> list[Record]:
        with self.db.cursor(row_factory=dict_row) as cur:
            return cur.execute(sql, args).fetchall()

    def find(self, sql: LiteralString, *args: object) -> Record:
        rows = self.all(sql, *args)
        return rows[0] if rows else {}

    def one(self, sql: LiteralString, *args: object) -> Record:
        r = self.find(sql, *args)
        check(r, "Resource unavailable in this contest.", 404)
        return r

    def execute(self, sql: LiteralString, *args: object) -> None:
        self.db.execute(sql, args)

    def lock(self, contest: str) -> None:
        self.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", contest)

    def current(self, c: str) -> str:
        return str(
            self.one(
                "SELECT snapshot FROM snapshots WHERE contest=%s ORDER BY epoch DESC LIMIT 1", c
            )["snapshot"]
        )
