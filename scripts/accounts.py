"""Owner-only local synthetic credentials. Never print secrets."""

import json
import os
import secrets
import sys
import tempfile

import psycopg
from psycopg.conninfo import conninfo_to_dict

from apps.api.auth import HASHER
from database.config import ROOT, dsn

ROLES = {
    "ada": "participant",
    "ben": "participant",
    "setter": "setter",
    "director": "director",
    "deputy": "director",
    "reviewer": "reviewer",
}


def provision(db: psycopg.Connection, passwords: dict[str, str]) -> None:
    for name, password in passwords.items():
        role = ROLES[name]
        db.execute(
            """INSERT INTO accounts(login,password_hash) VALUES(%s,%s)
            ON CONFLICT(login) DO UPDATE SET password_hash=excluded.password_hash""",
            (name, HASHER.hash(password)),
        )
        db.execute(
            "UPDATE sessions SET revoked=now() WHERE login=%s AND revoked IS NULL", (name,)
        )
        for contest in ["synthetic-1", "regional"]:
            if contest == "regional" and name not in ("director", "setter"):
                continue
            participant = name.title() if role == "participant" else None
            created = db.execute(
                "INSERT INTO memberships(contest,login,authority,participant) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (contest, name, role, participant),
            )
            if created.rowcount and role == "setter":
                db.execute(
                    "INSERT INTO assignments VALUES(%s,%s,'C') ON CONFLICT DO NOTHING",
                    (contest, name),
                )


def main() -> None:
    directory = ROOT / ".cache"
    directory.mkdir(exist_ok=True)
    name = conninfo_to_dict(dsn())["dbname"]
    path = directory / f"{name}-accounts.json"
    if path.exists() and "--reset" not in sys.argv:
        with psycopg.connect(dsn()) as db:
            if db.execute("SELECT count(*) FROM accounts").fetchone() == (len(ROLES),):
                print("Existing local accounts retained")
                return
    passwords = {key: secrets.token_urlsafe(20) for key in ROLES}
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as f:
        json.dump(passwords, f, indent=2)
    try:
        with psycopg.connect(dsn()) as db:
            provision(db, passwords)
        os.replace(f.name, path)
    finally:
        if os.path.exists(f.name):
            os.unlink(f.name)
    print("Generated local credentials under .cache/" + path.name)


if __name__ == "__main__":
    main()
