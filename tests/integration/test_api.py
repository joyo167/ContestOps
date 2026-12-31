import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo

from apps.api.main import create_app
from apps.api.repository import Repository
from database.config import dsn

BASE = "/api/v1/contests/synthetic-1"
CASE = "/incidents/inc-001"


@pytest.mark.parametrize(
    "path",
    [
        "",
        "/overview",
        "/snapshot",
        "/problems",
        "/problems/C/statements",
        "/submissions",
        "/submissions/s5/revisions",
        "/incidents",
        CASE,
        CASE + "/complaints",
        CASE + "/evidence",
        CASE + "/trace",
        "/complaints",
        "/standings",
        "/standings/Ada",
        "/simulations/correction-1",
        "/simulations/correction-1/impact",
    ],
)
def test_resources(client: TestClient, path: str) -> None:
    response = client.get(BASE + path)
    assert response.status_code == 200 and response.headers["X-Request-ID"]


def test_filters(client: TestClient) -> None:
    assert client.get(BASE + "/standings?offset=1&limit=1").json()["items"][0]["rank"] == 2
    assert client.get(BASE + "/standings?q=cam").json()["items"][0]["rank"] == 3
    assert client.get(BASE + "/complaints?problem=A&q=framing").json()["total"] == 1
    assert client.get(BASE + "/incidents?severity=High&problem=C").json()["total"] == 1
    trace = client.get(BASE + CASE + "/trace").json()
    assert [trace[k] for k in ("bits", "expected", "observed", "first_divergence")] == [
        "10101",
        "00101",
        "00100",
        5,
    ]
    assert client.get(BASE + "/submissions?problem=C").json()["total"] == 4
    assert (
        client.get(BASE + "/standings?proposal=correction-1").json()["items"][0]["participant"]
        == "Ada"
    )


@pytest.mark.parametrize(
    ("path", "status"),
    [
        ("/unknown", 404),
        ("/practice" + CASE, 404),
        ("/regional/submissions/s1/revisions", 404),
        ("/synthetic-1/standings?limit=-1", 422),
        ("/synthetic-1/incidents/inc-002/trace", 409),
    ],
)
def test_errors(client: TestClient, path: str, status: int) -> None:
    r = client.get("/api/v1/contests" + path)
    assert r.status_code == status
    assert r.json()["request_id"] == r.headers["X-Request-ID"]
    assert set(r.json()) == {"request_id", "code", "message"}


@pytest.mark.parametrize(
    ("version", "code"),
    [
        ("partial", "missing_candidate"),
        ("duplicate", "duplicate_candidate"),
        ("stale", "stale_snapshot"),
        ("ambiguous", "ambiguous_statement"),
    ],
)
def test_blocked(client: TestClient, repo: Repository, version: str, code: str) -> None:
    case = "/incidents/inc-003" if version == "ambiguous" else CASE
    r = client.post(
        BASE + case + "/simulations",
        json={"proposal": version, "snapshot": repo.contest("synthetic-1").snapshot},
    )
    assert r.status_code == (409 if version == "stale" else 422)
    assert r.json()["code"] == code and "impact" not in r.json()
    assert client.get(BASE + "/simulations/" + version).status_code == 404


def test_simulations(client: TestClient, repo: Repository) -> None:
    body = {"proposal": "correction-1", "snapshot": repo.contest("synthetic-1").snapshot}
    url = BASE + CASE + "/simulations"
    assert client.post(url, json={**body, "mode": "publish"}).status_code == 422
    assert client.post(url, json={**body, "snapshot": "0" * 64}).status_code == 409
    assert client.post(url, json={**body, "extra": True}).status_code == 422
    assert client.post(url, json={**body, "proposal": "ambiguous"}).status_code == 404
    a = client.post(url, json=body)
    assert a.json() == client.post(url, json=body).json()
    assert a.json()["impact"]["changed_verdicts"] == ["s4", "s5"]
    assert (
        client.post(url, json={**body, "proposal": "identical"}).json()["impact"][
            "changed_scores"
        ]
        == 0
    )
    assert repo.history("synthetic-1", "s4")[0].verdict == "WA"
    assert (
        len(
            repo.rows(
                "SELECT 1 FROM runs WHERE contest='synthetic-1' AND proposal='correction-1'"
            )
        )
        == 1
    )


def test_database_failure() -> None:
    with TestClient(
        create_app(make_conninfo(dsn(test=True), options="-c search_path=missing_schema"))
    ) as api:
        assert api.get("/api/v1/health").status_code == 200
        for path in ("/api/v1/ready", BASE):
            res = api.get(path)
            assert res.status_code == 503 and res.json()["code"] == "database_unavailable"
            assert "missing_schema" not in res.text


def test_catalog_and_lifecycle(client: TestClient) -> None:
    assert client.get("/api/v1/ready").json() == {"status": "ready"}
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    assert len(client.get("/api/v1/contests").json()) == 6
    assert client.post(BASE + "/standings").status_code == 405
    assert client.get(BASE + "/standings?limit=101").status_code == 422
    assert client.get(BASE + "/submissions?offset=99").json() == {"items": [], "total": 7}
    assert (
        "access-control-allow-origin"
        not in client.get(BASE, headers={"Origin": "https://example.com"}).headers
    )
