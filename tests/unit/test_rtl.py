import json
from typing import Any

import pytest

from database.config import ROOT
from integrations.rtl_v1 import comparable_board, snapshot
from packages.domain.models import ValidationError


@pytest.fixture
def export() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        (ROOT / "integrations/rtl-judge/scoring-v1.json").read_text()
    )
    return data


def test_source_standings(export: dict[str, Any]) -> None:
    # Independently worked from RTL GET standings. Ben's WA is simultaneous,
    # Ada's earlier WA is in the same minute, Cam's only attempt failed.
    export["submissions"].reverse()
    export["history"].reverse()
    board = comparable_board(export)
    assert [(e.rank, e.participant, e.solved, e.penalty) for e in board.entries] == [
        (1, "Ben", 1, 10),
        (2, "Ada", 1, 30),
    ]
    pair = board.pairs["Ada", "p1"]
    assert pair.first_ac and pair.first_ac.attempt == "a2" and pair.first_ac.revision == 2
    assert {r.attempt for r in pair.charged} == {"a1"}
    assert board.pairs["Cam", "p2"].penalty == 0
    # The separate worker's (attemptNum-1)*20 would charge Ben 20 here.
    assert (export["submissions"][1]["attemptNum"] - 1) * 20 == 20


@pytest.mark.parametrize("state", ["pending", "TLE", "RE", "CE", "ACCEPTED", ""])
def test_refuse_unsupported(export: dict[str, Any], state: str) -> None:
    export["submissions"][0]["verdict"] = state
    with pytest.raises(ValidationError, match="unsupported"):
        snapshot(export)


@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("contestId", "other", "foreign_contest"),
        ("attemptNum", 2, "ambiguous_attempt_numbers"),
        ("userId", "unknown", "ambiguous_attempt_numbers"),
        ("verdict", "AC", "source_mismatch"),
        ("submittedAt", "2026-01-01T00:10:01.000001Z", "unsupported"),
        ("submittedAt", "2026-01-01T01:00:00.001Z", "outside_window"),
        ("code", "forbidden", "unsupported"),
    ],
)
def test_mapping_failure(export: dict[str, Any], key: str, value: object, code: str) -> None:
    export["submissions"][0][key] = value
    with pytest.raises(ValidationError, match=code):
        snapshot(export)


def test_missing_history_and_tie(export: dict[str, Any]) -> None:
    export["submissions"][0]["submittedAt"] = "2026-01-01T00:10:59.000Z"
    with pytest.raises(ValidationError, match="incompatible_rank_tie"):
        comparable_board(export)
    export["history"].pop()
    with pytest.raises(ValidationError, match="pending"):
        snapshot(export)
    del export["history"]
    with pytest.raises(ValidationError, match="unsupported"):
        snapshot(export)


def test_incomplete_export(export: dict[str, Any]) -> None:
    export["submissions"].pop()
    with pytest.raises(ValidationError, match="incomplete_export"):
        snapshot(export)


def test_duplicate_event(export: dict[str, Any]) -> None:
    export["history"][0]["eventId"] = export["history"][1]["eventId"]
    with pytest.raises(ValidationError, match="duplicate_event"):
        snapshot(export)


def test_unknown_member(export: dict[str, Any]) -> None:
    export["userIds"].remove("Cam")
    with pytest.raises(ValidationError, match="unknown_participant"):
        snapshot(export)


def test_clock_boundaries(export: dict[str, Any]) -> None:
    export["submissions"][1]["submittedAt"] = export["contest"]["endTime"]
    export["submissions"][0]["submittedAt"] = export["contest"]["startTime"]
    # a3 now precedes a2 even though its attempt number is higher.
    assert comparable_board(export).entries[1].penalty == 31


def test_refuse_top_100_truncation(export: dict[str, Any]) -> None:
    players = [f"user-{i}" for i in range(101)]
    export.update(userIds=players, submissionCount=len(players), submissions=[], history=[])
    for player in players:
        export["submissions"].append(
            dict(
                contestId="rtl-demo",
                id=player,
                userId=player,
                problemId="p1",
                verdict="AC",
                attemptNum=1,
                submittedAt=export["contest"]["startTime"],
            )
        )
        export["history"].append(
            dict(
                contestId="rtl-demo", submissionId=player, eventId=player, order=1, verdict="AC"
            )
        )
    with pytest.raises(ValidationError, match="truncated_upstream_board"):
        comparable_board(export)


def test_missing_or_duplicate_source_versions(export: dict[str, Any]) -> None:
    first = export["history"].pop(0)
    with pytest.raises(ValidationError, match="revision_gap"):
        snapshot(export)
    export["history"].append({**first, "order": 2})
    with pytest.raises(ValidationError, match="duplicate_revision"):
        snapshot(export)
