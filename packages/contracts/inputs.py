"""Strict conversions for synthetic JSON. The caller supplies current proposal identity."""

import re
from datetime import datetime

from packages.domain.models import (
    Attempt,
    Contest,
    ContestClock,
    Diagnostic,
    EvidenceRef,
    Revision,
    ValidationError,
    Verdict,
    require,
)
from packages.domain.simulation import Candidate, Correction
from packages.domain.snapshot import Snapshot

_INSTANT = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
_UNITS = {"min": 60_000_000, "s": 1_000_000, "ms": 1_000, "us": 1}


def instant(text: str) -> datetime:
    require(type(text) is str and _INSTANT.fullmatch(text) is not None, "invalid_timestamp")
    try:
        return datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(Diagnostic("invalid_timestamp")) from exc


def elapsed_us(value: object, unit: str, clock: ContestClock) -> int:
    """Use integer ticks or exact decimal strings, never floating-point seconds."""
    if unit == "absolute":
        if not isinstance(value, str):
            raise ValidationError(Diagnostic("invalid_timestamp"))
        return clock.elapsed_us(instant(value))
    require(unit in _UNITS, "unknown_unit")
    require(type(value) in (str, int), "invalid_time")
    whole, _, fraction = str(value).partition(".")
    require(
        re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,6})?", str(value)) is not None, "invalid_time"
    )
    ticks = int(whole) * 1_000_000 + int(fraction.ljust(6, "0"))
    result, remainder = divmod(ticks * _UNITS[unit], 1_000_000)
    require(remainder == 0, "unsupported_precision")
    return result


def verdict(text: object) -> Verdict:
    try:
        return Verdict(_text(text))
    except ValueError as exc:
        raise ValidationError(Diagnostic("unknown_verdict")) from exc


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValidationError(Diagnostic("expected_string"))
    return value


def _number(value: object) -> int:
    if type(value) is not int:
        raise ValidationError(Diagnostic("expected_integer"))
    return value


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValidationError(Diagnostic("expected_list"))
    return value


def _row(value: object, size: int) -> list[object]:
    row = _list(value)
    require(len(row) == size, "invalid_row")
    return row


def _record(value: object, keys: set[str]) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != keys:
        raise ValidationError(Diagnostic("invalid_fields"))
    return value


def _registry(value: object) -> frozenset[str]:
    entries = _list(value)
    ids = frozenset(_text(v) for v in entries)
    require(len(ids) == len(entries), "duplicate_id")
    return ids


def parse_snapshot(data: object) -> Snapshot:
    d = _record(
        data, {"contest", "participants", "problems", "start", "epoch", "attempts", "revisions"}
    )
    clock = ContestClock(instant(_text(d["start"])))
    contest = Contest(
        _text(d["contest"]), _registry(d["participants"]), _registry(d["problems"]), clock
    )
    attempts = []
    for item in _list(d["attempts"]):
        owner, sid, player, problem, time, unit = _row(item, 6)
        attempts.append(
            Attempt(
                _text(owner),
                _text(sid),
                _text(player),
                _text(problem),
                elapsed_us(time, _text(unit), clock),
            )
        )
    revisions = []
    for item in _list(d["revisions"]):
        owner, sid, number, source, state = _row(item, 5)
        ref = EvidenceRef(_text(owner), _text(sid), _number(number), _text(source))
        revisions.append(Revision(ref, verdict(state)))
    return Snapshot(contest, _number(d["epoch"]), attempts, revisions)


def parse_candidates(data: object, expected: Correction) -> tuple[Candidate, ...]:
    d = _record(data, {"contest", "problem", "snapshot_id", "proposal_version", "results"})
    scope = Correction(
        _text(d["contest"]),
        _text(d["problem"]),
        _text(d["snapshot_id"]),
        _text(d["proposal_version"]),
    )
    # Even a zero-row delivery must bind to the expected correction.
    require(scope.contest == expected.contest, "foreign_contest")
    require(scope.problem == expected.problem, "outside_scope")
    require(scope.snapshot_id == expected.snapshot_id, "stale_snapshot")
    require(scope.proposal_version == expected.proposal_version, "stale_proposal")
    candidates = []
    for item in _list(d["results"]):
        sid, revision, source, state = _row(item, 4)
        ref = EvidenceRef(scope.contest, _text(sid), _number(revision), _text(source))
        candidates.append(Candidate(scope, ref, verdict(state)))
    return tuple(candidates)
