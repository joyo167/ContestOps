from typing import Any

import pytest
from fastapi.testclient import TestClient

from apps.api.repository import Repository

BASE = "/api/v1/contests/synthetic-1"
CASE = BASE + "/incidents/inc-001"
URL = CASE + "/scenarios"


def inputs(
    client: TestClient, changes: dict[str, str], contest: str = "synthetic-1"
) -> dict[str, Any]:
    e = client.get(f"/api/v1/contests/{contest}/incidents/inc-001/evidence").json()
    attempts = {a["attempt"]: a for a in e["attempts"]}
    return dict(
        snapshot=e["snapshot"]["snapshot"],
        contest=contest,
        incident="inc-001",
        problem="C",
        overrides=[
            dict(
                attempt=sid,
                revision=attempts[sid]["revision"],
                event=attempts[sid]["event"],
                verdict=v,
            )
            for sid, v in changes.items()
        ],
    )


@pytest.mark.parametrize(
    ("ada", "ben"), [(True, False), (False, True), (True, True), (False, False)]
)
def test_seven_attempts(client: TestClient, repo: Repository, ada: bool, ben: bool) -> None:
    evidence = client.get(CASE + "/evidence").json()
    runs = repo.rows("SELECT * FROM runs ORDER BY contest,proposal")
    data = inputs(client, {**({"s4": "AC"} if ada else {}), **({"s5": "WA"} if ben else {})})
    result = client.post(URL, json=data).json()
    assert result["mode"] == "hypothetical" and result["covered"] == 4
    assert result["calculation_ms"] > 0
    assert result["impact"]["changed_verdicts"] == [o["attempt"] for o in data["overrides"]]
    assert result["impact"]["changed_scores"] == int(ada) + int(ben)
    assert result["impact"]["changed_ranks"] == (2 if ada or ben else 0)
    assert result["impact"]["indirect"] == (
        ["Ben"] if ada and not ben else ["Ada"] if ben and not ada else []
    )
    board = {
        x["participant"]: (x["trial"]["rank"], x["trial"]["solved"], x["trial"]["penalty"])
        for x in result["changes"]
    }
    assert board == {
        "Ada": (1 if ada or ben else 2, 2, 30 if ada else 70),
        "Ben": (2 if ada or ben else 1, 1 if ben else 2, 12 if ben else 42),
        "Cam": (3, 1, 15),
    }
    assert client.get(CASE + "/evidence").json() == evidence
    assert repo.rows("SELECT * FROM runs ORDER BY contest,proposal") == runs
    assert client.get(BASE + "/simulations/" + result["scenario"]).status_code == 404


def test_identity_and_comparison(client: TestClient) -> None:
    a = inputs(client, {"s4": "AC"})
    b = inputs(client, {"s5": "WA"})
    both = inputs(client, {"s4": "AC", "s5": "WA"})
    results = [client.post(URL, json=x).json() for x in [a, b, both]]
    assert len({r["scenario"] for r in results}) == 3
    both["overrides"].reverse()
    replay = client.post(URL, json=both).json()
    assert (
        replay["scenario"] == results[2]["scenario"]
        and replay["changes"] == results[2]["changes"]
    )
    diff = client.post(URL, json=dict(b, reference=a)).json()
    assert diff["reference"] == results[0]["scenario"]
    assert diff["scenario"] == results[1]["scenario"]
    assert diff["impact"]["direct"] == ["Ada", "Ben"] and not diff["impact"]["changed_ranks"]
    for side, result in zip(("original", "trial"), results[:2], strict=True):
        expected = {d["participant"]: d["trial"] for d in result["changes"]}
        assert {d["participant"]: d[side] for d in diff["changes"]} == expected


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"attempt": "s1"}, "outside_scope"),
        ({"attempt": "r0001"}, "outside_scope"),
        ({"attempt": "unknown"}, "outside_scope"),
        ({"revision": 2}, "wrong_revision"),
        ({"event": "foreign"}, "wrong_revision"),
        ({"verdict": "PENDING"}, "invalid_request"),
        ({"revision": True}, "invalid_request"),
        ({"score": 20}, "invalid_request"),
    ],
)
def test_invalid_overrides(client: TestClient, change: dict[str, object], code: str) -> None:
    data = inputs(client, {"s4": "AC"})
    data["overrides"][0].update(change)
    response = client.post(URL, json=data)
    assert response.status_code in (409, 422) and response.json()["code"] == code


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"snapshot": "0" * 64}, "stale_snapshot"),
        ({"problem": "A"}, "outside_scope"),
        ({"contest": "regional"}, "foreign_contest"),
        ({"incident": "inc-003"}, "outside_scope"),
    ],
)
def test_scope(client: TestClient, change: dict[str, str], code: str) -> None:
    data = inputs(client, {})
    for request in [data | change, dict(data, reference=data | change)]:
        assert client.post(URL, json=request).json()["code"] == code


def test_missing_and_duplicate(client: TestClient) -> None:
    data = inputs(client, {"s4": "AC"})
    data["overrides"] *= 2
    assert client.post(URL, json=data).json()["code"] == "duplicate_override"
    for incident, problem, code in [
        ("inc-002", "A", "missing_evidence"),
        ("inc-003", "C", "ambiguous_statement"),
    ]:
        body = dict(inputs(client, {}), incident=incident, problem=problem)
        assert (
            client.post(BASE + "/incidents/" + incident + "/scenarios", json=body).json()[
                "code"
            ]
            == code
        )


def test_regional(client: TestClient) -> None:
    url = URL.replace("synthetic-1", "regional")
    ev = client.get(url.replace("/scenarios", "/evidence")).json()
    edits = {a["attempt"]: "WA" if a["verdict"] == "AC" else "AC" for a in ev["attempts"]}
    run = client.post(url, json=inputs(client, edits, "regional")).json()
    i = run["impact"]
    assert "Team-160" in i["entrants"] and "Team-159" in i["departures"]
    assert i["top_entered"] and i["top_left"]
    assert i["direct"] and i["indirect"] and i["changed_ranks"] > 100
    assert len(i["changed_verdicts"]) == run["covered"] == len(edits)
