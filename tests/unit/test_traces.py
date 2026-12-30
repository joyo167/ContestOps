import pytest

from packages.domain.models import ValidationError
from packages.domain.traces import Overlap, compare, minimal_witness
from scripts.demo import report


def test_overlap_witness() -> None:
    trace = compare("10101", "00100", policy=Overlap.REQUIRED, statement_version="v1")
    assert trace.first_divergence == 5 and trace.expected == "00101"
    assert trace.windows == ((1, 3), (3, 5)) and trace.statement_version == "v1"
    assert not trace.clarification_required
    assert minimal_witness(max_clocks=4) is None
    assert minimal_witness() == "10101"
    assert minimal_witness("11") == "111"
    assert minimal_witness("10", max_clocks=6) is None


@pytest.mark.parametrize(
    ("bits", "observed", "pattern", "first"),
    [
        ("", "", "1", None),
        ("1", "0", "101", None),
        ("1111", "0111", "11", None),
        ("10101", "00101", "101", None),
        ("1001", "0011", "10", 2),
        ("0", "1", "01", 1),
    ],
)
def test_comparison(bits: str, observed: str, pattern: str, first: int | None) -> None:
    result = compare(
        bits, observed, policy=Overlap.UNSPECIFIED, statement_version="unclear", pattern=pattern
    )
    assert result.first_divergence == first
    assert result.clarification_required


@pytest.mark.parametrize(
    ("bits", "observed", "pattern"),
    [("0", "", "1"), ("2", "1", "1"), ("1", "2", "1"), ("1", "1", ""), ("1", "1", "X")],
)
def test_malformed(bits: str, observed: str, pattern: str) -> None:
    with pytest.raises(ValidationError):
        compare(
            bits,
            observed,
            pattern=pattern,
            statement_version="version",
            policy=Overlap.REQUIRED,
        )


def test_bounded_search_and_statement() -> None:
    with pytest.raises(ValidationError, match="invalid_bound"):
        minimal_witness(max_clocks=17)
    with pytest.raises(ValidationError, match="empty_pattern"):
        minimal_witness("")
    with pytest.raises(ValidationError, match="invalid_id"):
        compare("", "", policy=Overlap.REQUIRED, statement_version="")


def test_demo_diagnostics() -> None:
    data = report()
    assert data["incomplete_rejection"] == [{"code": "missing_candidate", "subject": "s7"}]
    assert data["ambiguous"]["clarification_required"]
    assert data["trace"]["first_divergence"] == data["ambiguous"]["first_divergence"] == 5
