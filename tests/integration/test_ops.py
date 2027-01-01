import secrets
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from apps.api.repository import Repository
from apps.api.store import Record
from apps.worker.main import tick
from database.importer import ingest
from database.seeds.demo import sprint
from scripts.accounts import ROLES, provision

C = "synthetic-1"
BASE = "/api/ops/" + C
ORIGIN = "http://127.0.0.1:5173"
REPORT = dict(
    action="complaint",
    subject="Overlapping pulse",
    description="Check the last pulse",
    problem="C",
)
CREATE = dict(action="create", problem="C", title="Investigate overlap", severity="High")
type Users = dict[str, TestClient]


def signin(api: TestClient, user: str, password: str) -> None:
    api.headers.update({"Origin": ORIGIN, "X-CSRF": "login"})
    res = api.post("/api/ops/login", json=dict(login=user, password=password))
    assert res.status_code == 200
    api.headers["X-CSRF"] = res.json()["csrf"]


@pytest.fixture(scope="module")
def users(repo: Repository, isolated: str) -> Iterator[Users]:
    passwords = {name: secrets.token_urlsafe() for name in ROLES}
    with repo.pool.connection() as db, db.transaction():
        provision(db, passwords)
    with ExitStack() as stack:
        people = {}
        for name, value in passwords.items():
            api = stack.enter_context(TestClient(create_app(isolated)))
            signin(api, name, value)
            people[name] = api
        yield people


def send(api: TestClient, b: Record, key: str = "", code: int | None = None) -> Record:
    res = api.post(BASE + "/commands", json=b, headers={"Idempotency-Key": key or uuid4().hex})
    assert res.status_code in ([code] if code else [201, 202]), (res.status_code, res.text)
    return dict(res.json())


def view(api: TestClient) -> Record:
    res = api.get(BASE + "/workspace")
    assert res.status_code == 200, res.text
    return dict(res.json())


def race(*functions: Any) -> list[Any]:
    barrier = threading.Barrier(len(functions))

    def start(f: Any) -> Any:
        barrier.wait(timeout=10)
        return f()

    with ThreadPoolExecutor(len(functions)) as pool:
        return list(pool.map(start, functions))


@pytest.mark.parametrize(
    ("actor", "payload", "table"), [("ada", REPORT, "receipts"), ("director", CREATE, "cases")]
)
def test_concurrent_receipts(
    users: Users, repo: Repository, actor: str, payload: Record, table: str
) -> None:
    key = uuid4().hex
    api = users[actor]

    def create() -> Record:
        return send(api, payload, key)

    a, b = race(create, create)
    assert a == b
    sql = (
        "SELECT 1 FROM receipts WHERE id=%s"
        if table == "receipts"
        else "SELECT 1 FROM cases WHERE id=%s"
    )
    assert len(repo.rows(sql, a["id"])) == 1
    assert len(repo.rows("SELECT 1 FROM requests WHERE key=%s", key)) == 1
    send(
        api,
        {**payload, ("subject" if actor == "ada" else "title"): "Changed request"},
        key,
        409,
    )
    if actor == "ada":
        assert len(repo.rows("SELECT 1 FROM jobs WHERE resource=%s", a["id"])) == 1


def test_private(users: Users, client: TestClient) -> None:
    assert client.get(BASE + "/workspace").status_code == 401
    ada = users["ada"]
    assert ada.get("/api/ops/regional/workspace").status_code == 403
    send(ada, dict(REPORT, attempt="s5"), code=403)
    key = send(ada, dict(REPORT, attempt="s4"))["id"]
    assert ada.get(BASE + "/receipts/" + key).status_code == 200
    assert users["ben"].get(BASE + "/receipts/" + key).status_code == 404
    assert not view(ada)["cases"] and not view(ada)["history"]
    assert key not in client.get("/api/v1/contests/synthetic-1/complaints").text
    for name in ("ada", "setter", "reviewer"):
        send(users[name], CREATE, code=403)
    assert not view(users["setter"])["reports"]
    assert (
        ada.post(
            BASE + "/commands",
            json=REPORT,
            headers={"Idempotency-Key": uuid4().hex, "X-CSRF": "absent"},
        ).status_code
        == 403
    )
    assert (
        ada.post("/api/ops/logout", headers={"Origin": "https://example.com"}).status_code
        == 403
    )


def drain(repo: Repository) -> None:
    for _ in range(50):
        if not tick(repo, "integration"):
            return
    pytest.fail("Worker did not drain")


def opened(users: Users, source: str = "inc-001") -> Record:
    d = users["director"]
    key = send(d, CREATE)["id"]
    for v, (action, value) in enumerate(
        [("assign", "setter"), ("attach", source), ("transition", "Investigating")], 1
    ):
        send(d, dict(case_id=key, version=v, action=action, value=value))
    return dict(case_id=key, version=4)


def prepared(users: Users, repo: Repository, scope: Record) -> Record:
    api = users["setter"]
    op = send(api, dict(scope, action="investigate"), code=202)
    assert users["ada"].get(op["status_url"]).status_code == 403
    drain(repo)
    assert api.get(op["status_url"]).json()["status"] == "Completed"
    f = next(x for x in view(api)["files"] if x["id"] == op["id"])
    return dict(
        scope,
        action="propose",
        evidence=f["id"],
        statement=f["statement"],
        snapshot=f["snapshot"],
        candidates=f["candidates"],
        rationale="Use the complete overlapping fixture",
    )


def pending(users: Users, repo: Repository) -> Record:
    api = users["setter"]
    scope = opened(users)
    body = prepared(users, repo, scope)
    send(api, dict(body, candidates=body["candidates"][:-1]), code=422)
    lines = [dict(x) for x in body["candidates"]]
    lines[0]["verdict"] = "WA" if lines[0]["verdict"] == "AC" else "AC"
    send(api, dict(body, candidates=lines), code=422)
    p = send(api, body)["id"]
    req = dict(scope, proposal=p)
    op = send(api, dict(req, action="simulate"), code=202)
    drain(repo)
    send(api, dict(req, action="submit"))
    row = next(x for x in view(users["director"])["proposals"] if x["id"] == p)
    assert row["report"]["coverage"] == 4 and row["result"]["impact"]["changed_scores"] == 2
    return dict(
        req,
        action="approve",
        review=op["id"],
        expected_active=row["active"],
        rationale="Confirmed all four pinned outcomes",
    )


def test_ambiguous_and_assignment(users: Users, repo: Repository) -> None:
    req = prepared(users, repo, opened(users, "inc-003"))
    assert not req["candidates"]
    send(users["setter"], req, code=409)
    d = users["director"]
    foreign = send(d, dict(CREATE, problem="A"))["id"]
    send(d, dict(case_id=foreign, version=1, action="assign", value="setter"), code=403)
    assert foreign not in str(view(users["setter"]))
    send(users["setter"], dict(action="investigate", case_id=foreign, version=1), code=403)


def test_decision_atomicity(users: Users, repo: Repository) -> None:
    b = pending(users, repo)
    d = users["director"]
    for actor in ("reviewer", "setter", "ada"):
        send(users[actor], b, code=403)
    send(d, dict(b, rationale=" "), code=422)
    send(d, dict(b, rationale=".........."), code=422)
    send(d, dict(b, expected_active="wrong"), code=409)
    key = uuid4().hex
    with repo.pool.connection() as db:
        db.execute(
            "CREATE FUNCTION fail_commit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'test'; END $$"
        )
        db.execute(
            "CREATE TRIGGER fail BEFORE INSERT ON requests FOR EACH ROW EXECUTE FUNCTION fail_commit()"
        )
        try:
            send(d, b, key, 503)
        finally:
            db.execute("DROP TRIGGER fail ON requests")
        for table in ["decisions", "active_reviews"]:
            assert not repo.rows(
                "SELECT 1 FROM decisions WHERE review=%s"
                if table == "decisions"
                else "SELECT 1 FROM active_reviews WHERE review=%s",
                b["review"],
            )
        assert not repo.rows(
            "SELECT 1 FROM audit WHERE action='approve' AND resource=%s", b["review"]
        )
        assert not repo.rows("SELECT 1 FROM requests WHERE key=%s", key)
        assert (
            repo.rows("SELECT state FROM reviews WHERE id=%s", b["review"])[0]["state"]
            == "Pending"
        )
        before = len(repo.rows("SELECT event FROM outbox"))
        receipt = send(d, b, key)
        assert send(d, b, key) == receipt
        assert len(repo.rows("SELECT event FROM outbox")) == before + 1
        db.execute(
            "UPDATE memberships SET enabled=false WHERE login='director' AND contest='synthetic-1'"
        )
        try:
            send(d, b, key, 403)
        finally:
            db.execute("UPDATE memberships SET enabled=true WHERE login='director'")
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("DELETE FROM audit")
    drain(repo)
    assert view(users["setter"])["inbox"]
    assert repo.history(C, "s4")[0].verdict == "WA"


@pytest.mark.parametrize("other", ["approve", "reject"])
def test_decision_race(users: Users, repo: Repository, other: str) -> None:
    b = pending(users, repo)

    def cast(name: str, action: str) -> int:
        return (
            users[name]
            .post(
                BASE + "/commands",
                json=dict(b, action=action),
                headers={"Idempotency-Key": uuid4().hex},
            )
            .status_code
        )

    assert sorted(race(lambda: cast("director", "approve"), lambda: cast("deputy", other))) == [
        201,
        409,
    ]
    assert len(repo.rows("SELECT * FROM decisions WHERE review=%s", b["review"])) == 1
    assert (
        len(
            repo.rows(
                "SELECT * FROM audit WHERE resource=%s AND action IN ('approve','reject')",
                b["review"],
            )
        )
        == 1
    )


def test_more_and_rejection(users: Users, repo: Repository) -> None:
    b = pending(users, repo)
    send(users["director"], dict(b, action="request_evidence"))
    assert not repo.rows("SELECT 1 FROM decisions WHERE review=%s", b["review"])
    b = pending(users, repo)
    send(users["director"], dict(b, action="reject"))
    active = repo.rows("SELECT review FROM active_reviews WHERE contest=%s", C)
    assert (active[0]["review"] if active else None) == b["expected_active"]


def test_review_storage_guards(users: Users, repo: Repository) -> None:
    b = pending(users, repo)
    with repo.pool.connection() as db:
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("UPDATE reviews SET result='{}'::jsonb WHERE id=%s", (b["review"],))
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute(
                "INSERT INTO active_reviews VALUES(%s,'C',%s) ON CONFLICT(contest,problem) DO UPDATE SET review=excluded.review",
                (C, b["review"]),
            )
        assert not db.execute(
            "SELECT 1 FROM decisions WHERE review=%s", (b["review"],)
        ).fetchone()
    send(users["director"], b)
    drain(repo)
    assert view(users["setter"])["inbox"]
    with repo.pool.connection() as db:
        db.execute("DELETE FROM assignments WHERE contest=%s AND login='setter'", (C,))
        try:
            setter = view(users["setter"])
            assert not setter["cases"] and not setter["files"] and not setter["inbox"]
        finally:
            db.execute("INSERT INTO assignments VALUES(%s,'setter','C')", (C,))


def test_import(users: Users, repo: Repository) -> None:
    d = users["director"]
    op = send(d, dict(action="import"), code=202)
    drain(repo)
    assert d.get(op["status_url"]).json()["status"] == "Completed"


def test_group_history_and_updates(users: Users, repo: Repository) -> None:
    d = users["director"]
    key = send(d, CREATE)["id"]
    report = send(users["ada"], REPORT)["id"]
    second = send(users["ben"], REPORT)["id"]

    def edit(version: int, action: str, value: str, reason: str = "", code: int = 201) -> None:
        send(
            d,
            dict(case_id=key, version=version, action=action, value=value, rationale=reason),
            code=code,
        )

    edit(1, "link", report)
    edit(2, "link", second)
    edit(3, "unlink", report)
    assert repo.rows("SELECT receipt FROM groupings WHERE case_id=%s", key) == [
        dict(receipt=second)
    ]
    edit(4, "severity", "Low")
    edit(4, "note", "An internal staff note")
    edit(4, "transition", "Resolved", code=409)
    edit(4, "transition", "Dismissed")
    edit(5, "transition", "Reopened", code=422)
    edit(5, "transition", "Reopened", "Fresh trace supplied")
    assert repo.rows("SELECT state FROM cases WHERE id=%s", key) == [dict(state="Reopened")]
    send(d, dict(action="update", message="We are checking problem C."))
    participant = view(users["ada"])
    assert participant["updates"] and "internal staff note" not in str(participant)
    assert any(
        x["case_id"] == key and x["action"] == "note"
        for x in view(users["reviewer"])["history"]
    )


def test_supersession_and_controlled_replay(users: Users, repo: Repository) -> None:
    d = users["director"]
    scope = opened(users)
    op = send(users["setter"], dict(action="investigate", **scope))
    send(d, dict(action="transition", value="Awaiting evidence", **scope))
    drain(repo)
    assert d.get(op["status_url"]).json()["status"] == "Superseded"
    assert not repo.rows("SELECT * FROM evidence_versions WHERE id=%s", op["id"])
    job = send(d, dict(action="import"))["job"]
    with repo.pool.connection() as db:
        db.execute(
            "UPDATE jobs SET state='Failed',attempts=budget,finished=now() WHERE id=%s", (job,)
        )
    retry = dict(action="retry", job=job)
    send(users["reviewer"], retry, code=403)
    send(d, retry, code=202)
    drain(repo)
    assert repo.rows("SELECT state FROM jobs WHERE id=%s", job) == [dict(state="Completed")]
    assert repo.rows("SELECT actor FROM audit WHERE resource=%s AND action='retry'", job) == [
        dict(actor="director")
    ]
    send(d, retry, code=409)


def test_stale_and_revoked(users: Users, repo: Repository) -> None:
    b = pending(users, repo)
    with repo.pool.connection() as db:
        db.execute("UPDATE memberships SET enabled=false WHERE login='director'")
        send(users["director"], b, code=403)
        db.execute("UPDATE memberships SET enabled=true WHERE login='director'")
        batch = sprint()
        batch["snapshot"]["epoch"] = 2
        batch["snapshot"]["revisions"].append([C, "s4", 2, "new-event", "AC"])
        ingest(db, batch)
    for action in ("approve", "reject"):
        send(users["director"], dict(b, action=action), code=409)
    assert not repo.rows("SELECT * FROM decisions WHERE review=%s", b["review"])


def test_monitor_clock_and_authority(
    users: Users, repo: Repository, client: TestClient
) -> None:
    url = BASE + "/monitor"
    d = users["director"]
    assert client.get(url).status_code == 401
    for user in ("ada", "setter"):
        assert users[user].get(url).status_code == 403
    send(users["reviewer"], dict(action="replay"), code=403)
    initial = send(d, dict(action="replay"), code=202)
    drain(repo)
    run = initial["id"]

    def read() -> Record:
        response = users["reviewer"].get(url)
        assert response.status_code == 200
        assert all(
            x not in response.text
            for x in ("truth", "scenario", "onset", "cause", "affected", "expected_response")
        )
        return dict(response.json())

    assert read()["status"] == "Paused" and read()["delivered"] == 0
    send(d, dict(action="step", run=run))
    assert read()["delivered"] == 1
    body = dict(run=run, alert="handbook-C-1200", revision=1, action="open_case")
    send(d, body, code=404)
    params = dict(run=run, problem="C", bucket=1200, alert=body["alert"])
    raw = BASE + "/observations"
    assert d.get(raw, params=params).status_code == 404
    assert users["ada"].get(raw, params=params).status_code == 403
    send(d, dict(action="advance", run=run, seconds=1500))
    a = read()["alerts"][0]
    assert a["state"] == "Confirmed" and a["available"] == 1470
    assert a["contributors"][0]["transition"] == []
    assert d.get(raw, params=dict(params, revision=2)).status_code == 404
    assert "refs" not in a["contributors"][0]["trigger"][0]
    evidence = d.get(raw, params=params).json()
    assert evidence and all(e["arrived"] <= 1470 for e in evidence)
    send(users["reviewer"], body, code=403)
    send(d, dict(body, action="acknowledge"))
    key = uuid4().hex
    first = send(d, body, key)
    assert send(d, body, key) == first
    send(d, body, code=409)
    assert read()["alerts"][0]["case_id"] == first["id"]
    assert len(repo.rows("SELECT * FROM alert_links WHERE run=%s", run)) == 1
    assert (
        len(
            repo.rows(
                "SELECT * FROM audit WHERE action='open_case' AND resource=%s", first["id"]
            )
        )
        == 1
    )
    send(d, dict(action="advance", run=run, seconds=1100))
    alerts = read()["alerts"]
    assert [x["state"] for x in alerts] == ["Confirmed", "Recovering", "Recovered"]
    assert [x["available"] for x in alerts] == [1470, 2310, 2430]
    assert a["contributors"] == alerts[0]["contributors"]
    assert d.get(raw, params=params).json() == evidence
    member = alerts[-1]["contributors"][0]
    assert [(w["wa"], w["settled"]) for w in member["trigger"]] == [(74, 78), (82, 82)]
    assert [(w["wa"], w["settled"], w["wrong"]) for w in member["transition"]] == [
        (27, 68, 27 / 68),
        (37, 90, 37 / 90),
    ]
    assert alerts[1]["contributors"][0]["transition"] == member["transition"][:1]
    assert max(w["available"] for w in member["comparison"]) <= 1470
    assert [
        r["n"]
        for r in repo.rows(
            "SELECT cardinality(refs) AS n FROM alert_evidence WHERE run=%s ORDER BY revision",
            run,
        )
    ] == [328, 138, 320]
    for part in ("trigger", "transition"):
        for w in member[part]:
            selection = dict(
                params, revision=3, contributor=member["key"], part=part, bucket=w["start"]
            )
            page = users["reviewer"].get(raw, params=selection).json()
            assert page and all(
                e["arrived"] <= w["available"]
                and w["start"] <= e["submitted"] < w["start"] + 120
                for e in page
            )
            assert users["setter"].get(raw, params=selection).status_code == 403
            assert d.get(raw, params=dict(selection, problem="A")).status_code == 404
            if part == "transition":
                assert d.get(raw, params=dict(selection, revision=1)).status_code == 404
    assert d.get(raw, params=dict(params, part="trigger")).status_code == 422
    send(d, dict(body, action="dismiss_alert", rationale="Earlier reading"), code=409)
    send(d, dict(body, action="dismiss_alert", revision=3, rationale="Resolved in the replay"))
    assert read()["alerts"][0]["dismissal"]
    assert not repo.rows("SELECT 1 FROM decisions WHERE review=%s", run)

    # A second synthetic replay overlaps complaint and handbook screens.
    other = send(d, dict(action="replay", seed=4, previous=run), code=202)["id"]
    drain(repo)
    send(d, dict(action="advance", run=other, seconds=2100))
    grouped = read()["alerts"]
    assert len({x["key"] for x in grouped}) == 1
    assert [x["state"] for x in grouped] == ["Confirmed"] * 4
    assert [x["state"] for x in grouped[-1]["contributors"]] == ["Confirmed", "Recovered"]
    reports = dict(
        params,
        run=other,
        revision=2,
        contributor="complaints-C-1680",
        part="trigger",
        bucket=1680,
    )
    page = d.get(raw, params=reports).json()
    assert page and all(1680 <= e["submitted"] < 1800 and e["arrived"] <= 1830 for e in page)
    assert d.get(raw, params=dict(reports, revision=1)).status_code == 404
    assert d.get(raw, params=params).status_code == 409


def test_routing_permissions_and_history(
    users: Users, repo: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    drain(repo)
    d = users["director"]
    url = BASE + "/routing"
    for name in ("ada", "setter", "reviewer"):
        assert users[name].get(url).status_code == 403
        assert users[name].get(url + "/model").status_code == 403
        assert users[name].post(url + "/try", json={"text": "hello"}).status_code == 403
    assert users["deputy"].get("/api/ops/regional/routing").status_code == 403
    original = send(
        users["ada"],
        dict(
            REPORT,
            subject="Queue pending",
            description="The worker is stuck processing my submission.",
        ),
    )
    key = original["id"]
    drain(repo)

    def history() -> list[Record]:
        return [x for x in d.get(url).json()["history"] if x["receipt"] == key]

    first = history()[0]
    assert first["action"] == "prediction" and first["fingerprint"]
    assert "prediction" not in users["ada"].get(BASE + "/receipts/" + key).text
    before = d.get(url).json()
    assert d.get(url + "/model").status_code == 200
    assert d.post(url + "/try", json={"text": "no verdict yet"}).status_code == 200
    assert d.get(url).json() == before
    cmd = dict(action="assign_route", receipt=key, category="Execution", revision=1)
    for role in ("ada", "reviewer", "setter"):
        send(users[role], cmd, code=403)
    assert (
        d.post(
            "/api/ops/regional/commands", json=cmd, headers={"Idempotency-Key": uuid4().hex}
        ).status_code
        == 404
    )

    def choose(user: str) -> int:
        return (
            users[user]
            .post(BASE + "/commands", json=cmd, headers={"Idempotency-Key": uuid4().hex})
            .status_code
        )

    assert sorted(race(lambda: choose("director"), lambda: choose("deputy"))) == [201, 409]
    assert history()[-1]["category"] == "Execution"
    monkeypatch.setenv("CONTESTOPS_ML_DISABLED", "1")
    reclass = dict(receipt=key, revision=2, action="reclassify")
    token = uuid4().hex
    receipt = send(d, reclass, token, 202)
    assert receipt == send(d, reclass, token, 202)
    send(d, reclass, code=409)
    drain(repo)
    assert (
        len(history()) == 3
        and history()[0] == first
        and history()[-1]["prediction"]["status"] == "Unavailable"
    )
    assert not d.get(url + "/model").json()["available"]
    send(d, dict(action="accept_route", revision=3, receipt=key), code=409)
    send(d, dict(cmd, revision=3))
    send(d, dict(receipt=key, revision=4, action="defer_route"))
    assert len(history()) == 5
    assert (
        repo.rows("SELECT description FROM receipts WHERE contest=%s AND id=%s", C, key)[0][
            "description"
        ]
        == "The worker is stuck processing my submission."
    )
    assert (
        len(repo.rows("SELECT * FROM audit WHERE action='reclassify' AND resource=%s", key))
        == 1
    )
    other = send(users["ada"], REPORT)
    drain(repo)
    assert repo.rows("SELECT prediction FROM routing_events WHERE receipt=%s", other["id"])[0][
        "prediction"
    ]["manual"]


def test_routing_lease_recovery(
    users: Users, repo: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    from apps.api.store import Store
    from apps.worker import queue
    from apps.worker.main import process

    drain(repo)
    monkeypatch.setattr(queue, "BASE", 0)
    key = send(users["ada"], REPORT)["id"]
    with repo.pool.connection() as db, db.transaction():
        old = queue.claim(Store(db), "first")
        assert old["resource"] == key
        db.execute("UPDATE jobs SET lease=now()-interval '1 second' WHERE id=%s", (old["id"],))
    with repo.pool.connection() as db, db.transaction():
        replacement = queue.claim(Store(db), "second")
    assert old["id"] == replacement["id"] and old["token"] != replacement["token"]
    process(repo, old)
    assert not repo.rows("SELECT 1 FROM routing_events WHERE receipt=%s", key)
    process(repo, replacement)
    process(repo, replacement)
    assert len(repo.rows("SELECT 1 FROM routing_events WHERE receipt=%s", key)) == 1
