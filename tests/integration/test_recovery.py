import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from apps.api.auth import digest
from apps.api.repository import Repository
from apps.api.store import Record, Store, uid
from apps.worker import queue as q
from apps.worker.main import commit, process, tick
from scripts.accounts import provision

C = "synthetic-1"
URL = "/api/ops"


@pytest.fixture(scope="module")
def account(repo: Repository) -> str:
    password = secrets.token_urlsafe()
    with repo.pool.connection() as db:
        provision(db, {"director": password})
    return password


def test_sessions(client: TestClient, repo: Repository, account: str) -> None:
    creds = dict(login="director", password=account)
    headers = {"Origin": "http://127.0.0.1:5173", "X-CSRF": "login"}
    assert client.post(URL + "/login", json=creds).status_code == 403
    first = client.post(URL + "/login", json=creds, headers=headers)
    assert (
        "HttpOnly" in first.headers["set-cookie"]
        and "samesite=strict" in first.headers["set-cookie"].lower()
    )
    token = client.cookies["co_session"]
    assert (
        token not in first.text and "password" not in first.text and "digest" not in first.text
    )
    assert repo.rows("SELECT 1 FROM sessions WHERE digest=%s", digest(token))
    second = client.post(URL + "/login", json=creds, headers=headers)
    assert (
        token != client.cookies["co_session"] and first.json()["csrf"] != second.json()["csrf"]
    )
    assert repo.rows(
        "SELECT 1 FROM sessions WHERE digest=%s AND revoked IS NOT NULL", digest(token)
    )
    headers["X-CSRF"] = second.json()["csrf"]
    assert client.post(URL + "/logout", headers=headers).status_code == 200
    assert client.get(URL + "/me").status_code == 401
    headers["X-CSRF"] = "login"
    session = client.post(URL + "/login", json=creds, headers=headers)
    headers["X-CSRF"] = session.json()["csrf"]
    assert client.post(URL + "/sessions/revoke", headers=headers).status_code == 200
    assert client.get(URL + "/me").status_code == 401
    headers["X-CSRF"] = "login"
    client.post(URL + "/login", json=creds, headers=headers)
    with repo.pool.connection() as db:
        db.execute("UPDATE sessions SET expires=now()-interval '1 second'")
    assert client.get(URL + "/me").status_code == 401


def test_limits(client: TestClient, account: str) -> None:
    headers = {"Origin": "http://127.0.0.1:5173", "X-CSRF": "login"}
    bad = client.post(
        URL + "/login",
        json=dict(login="director", password=secrets.token_urlsafe()),
        headers=headers,
    )
    for _ in range(10):
        unknown = client.post(
            URL + "/login",
            json=dict(login="unknown", password=secrets.token_urlsafe()),
            headers=headers,
        )
        assert (
            unknown.status_code == bad.status_code == 401
            and unknown.json()["message"] == bad.json()["message"]
        )
    assert (
        client.post(
            URL + "/login",
            json=dict(login="unknown", password=secrets.token_urlsafe()),
            headers=headers,
        ).status_code
        == 429
    )


def new(repo: Repository) -> str:
    with repo.pool.connection() as db, db.transaction():
        q.notify(Store(db), C, "director", "director", "Delivery test")
        return str(Store(db).one("SELECT job FROM outbox ORDER BY created DESC LIMIT 1")["job"])


def claim(repo: Repository) -> Record:
    with repo.pool.connection() as db, db.transaction():
        return q.claim(Store(db), uid())


def expire(repo: Repository, job: str) -> None:
    with repo.pool.connection() as db:
        db.execute("UPDATE jobs SET lease=now()-interval '1 second' WHERE id=%s", (job,))


def test_lease_takeover(
    repo: Repository, account: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(q, "BASE", 0)
    key = new(repo)
    barrier = Barrier(2)

    def simultaneous(n: int) -> Record:
        with repo.pool.connection() as db, db.transaction():
            barrier.wait(timeout=5)
            return q.claim(Store(db), str(n))

    with ThreadPoolExecutor(2) as pool:
        got = [j for j in pool.map(simultaneous, [1, 2]) if j]
    assert len(got) == 1
    old = got[0]
    with repo.pool.connection() as db:
        assert q.heartbeat(Store(db), old)
    expire(repo, key)
    with repo.pool.connection() as db:
        assert not q.heartbeat(Store(db), old)
        with pytest.raises(q.LostLease), db.transaction():
            commit(Store(db), old, {})
    fresh = claim(repo)
    assert fresh["id"] == key and fresh["attempts"] == 2 and fresh["token"] != old["token"]
    process(repo, old)
    assert not repo.rows("SELECT 1 FROM inbox WHERE event=%s", old["resource"])
    process(repo, fresh)
    assert len(repo.rows("SELECT 1 FROM inbox WHERE event=%s", old["resource"])) == 1
    assert (
        len(repo.rows("SELECT 1 FROM job_attempts WHERE job=%s AND ended IS NOT NULL", key))
        == 2
    )


def test_last_expiry(repo: Repository, account: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(q, "BUDGET", 1)
    key = new(repo)
    assert claim(repo)["id"] == key
    expire(repo, key)
    assert not claim(repo)
    assert repo.rows("SELECT state FROM jobs WHERE id=%s", key) == [{"state": "Failed"}]


def test_outbox_interrupt_and_duplicate(
    repo: Repository, account: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(q, "BASE", 0)
    key = new(repo)
    job = claim(repo)
    with repo.pool.connection() as db:
        db.execute("""CREATE FUNCTION interrupt() RETURNS trigger LANGUAGE plpgsql AS $$
          BEGIN IF NEW.state='Completed' THEN RAISE EXCEPTION 'test'; END IF; RETURN NEW; END $$""")
        db.execute(
            "CREATE TRIGGER interrupted BEFORE UPDATE ON jobs FOR EACH ROW EXECUTE FUNCTION interrupt()"
        )
        try:
            process(repo, job)
        finally:
            db.execute("DROP TRIGGER interrupted ON jobs")
        assert not repo.rows("SELECT * FROM inbox WHERE event=%s", job["resource"])
        assert (
            repo.rows("SELECT state FROM jobs WHERE id=%s", key)[0]["state"] == "Retry waiting"
        )
        assert tick(Repository(repo.pool), "restarted")
        with db.transaction():
            q.enqueue(Store(db), C, "director", "notification", job["resource"])
        assert tick(repo, "replay")
    assert len(repo.rows("SELECT * FROM inbox WHERE event=%s", job["resource"])) == 1


def test_invalid_never_auto_retries(repo: Repository, account: str) -> None:
    with repo.pool.connection() as db:
        key = q.enqueue(Store(db), C, "director", "complaint", "missing")
    assert tick(repo, "validation")
    assert not tick(repo, "validation")
    assert repo.rows("SELECT state,attempts FROM jobs WHERE id=%s", key) == [
        dict(state="Quarantined", attempts=1)
    ]
