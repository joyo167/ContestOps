"""Synthetic serial detector evidence. Never executes participant solutions."""

from dataclasses import dataclass
from enum import StrEnum
from itertools import product

from .models import identifier, require


class Overlap(StrEnum):
    REQUIRED = "required"
    UNSPECIFIED = "unspecified"


@dataclass(frozen=True, slots=True)
class TraceComparison:
    statement_version: str
    policy: Overlap
    pattern: str
    bits: str
    windows: tuple[tuple[int, int], ...]
    expected: str
    observed: str
    first_divergence: int | None

    @property
    def clarification_required(self) -> bool:
        return self.policy is Overlap.UNSPECIFIED


def _binary(value: str) -> None:
    require(type(value) is str and set(value) <= set("01"), "invalid_binary")


def _detect(
    bits: str, pattern: str, *, overlap: bool
) -> tuple[str, tuple[tuple[int, int], ...]]:
    pulses = ["0"] * len(bits)
    windows = []
    start = 0
    while (i := bits.find(pattern, start)) != -1:
        end = i + len(pattern)
        pulses[end - 1] = "1"
        windows.append((i + 1, end))
        start = i + 1 if overlap else end
    return "".join(pulses), tuple(windows)


def compare(
    bits: str, observed: str, *, statement_version: str, policy: Overlap, pattern: str = "101"
) -> TraceComparison:
    identifier(statement_version, "statement")
    require(isinstance(policy, Overlap), "invalid_policy")
    for seq in bits, observed, pattern:
        _binary(seq)
    require(bool(pattern), "empty_pattern")
    require(len(bits) == len(observed), "trace_length")
    expected, windows = _detect(bits, pattern, overlap=True)
    first = next(
        (i for i, (a, b) in enumerate(zip(expected, observed, strict=True), 1) if a != b), None
    )
    return TraceComparison(
        statement_version, policy, pattern, bits, windows, expected, observed, first
    )


def minimal_witness(pattern: str = "101", *, max_clocks: int = 10) -> str | None:
    """Shortest lexicographic input distinguishing overlapping and reset detectors."""
    _binary(pattern)
    require(bool(pattern), "empty_pattern")
    require(type(max_clocks) is int and 0 <= max_clocks <= 16, "invalid_bound")
    for n in range(len(pattern), max_clocks + 1):
        for digits in product("01", repeat=n):
            bits = "".join(digits)
            if (
                _detect(bits, pattern, overlap=True)[0]
                != _detect(bits, pattern, overlap=False)[0]
            ):
                return bits
    return None
