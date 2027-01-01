import json
from pathlib import Path

import pytest

from intelligence.inference.routing import (
    LABELS,
    LocalRouter,
    activate,
    checksum,
    registry,
    rollback,
    tokens,
    verified,
)
from intelligence.training.corpus import audit, generate


def test_manifest_and_schema() -> None:
    rows = generate()
    assert generate() == rows and audit(rows)["exact"] == 0
    assert len({r["scenario_family"] for r in rows}) == 120
    assert {r["primary_label"] for r in rows} == set(LABELS)
    assert tokens("AC WA TLE 10101 clk_net posedge") == [
        "ac",
        "wa",
        "tle",
        "10101",
        "clk_net",
        "posedge",
    ]


@pytest.mark.parametrize(
    "field,value",
    [
        ("primary_label", "Faulty"),
        ("severity", ""),
        ("report_id", "r0001"),
        ("split", "test"),
        ("raw_redacted_text", "statement"),
    ],
)
def test_invalid_corpus(field: str, value: str) -> None:
    rows = generate()
    rows[0][field] = rows[1][field] if field == "raw_redacted_text" else value
    with pytest.raises(ValueError):
        audit(rows)


def test_cross_partition_near_duplicate() -> None:
    rows = generate()
    other = next(r for r in rows if r["split"] != rows[0]["split"])
    other["raw_redacted_text"] = rows[0]["raw_redacted_text"] + " ok"
    with pytest.raises(ValueError, match="Near duplicate"):
        audit(rows)


def test_reload_and_threshold(tmp_path: Path) -> None:
    pytest.importorskip("sklearn")
    from intelligence.training.fit import fit

    rows = [r for r in generate() if r["split"] == "train"]
    model = fit("handbook", rows)
    assert "secret_holdout" not in model["parts"][0]["vocab"]
    assert "report_id" not in model["parts"][0]["vocab"]
    text = "login failed login account password"
    first = LocalRouter(model | {"threshold": 0}, "test").predict(text)
    assert first["category"] == "Access" and not first["manual"]
    model["threshold"] = 2.0

    def save(n: int) -> str:
        blob = json.dumps(
            dict(format=n, labels=LABELS, models={"example": model}, selected="example")
        ).encode()
        key = checksum(blob)
        (tmp_path / (key + ".json")).write_bytes(blob)
        return key

    key = save(1)
    activate(key, tmp_path)
    loaded = verified(key, tmp_path)["models"]["example"]
    p = LocalRouter(loaded, key)
    assert p.predict(text)["manual"] and p.predict(text)["score"] == first["score"]
    assert all(p.predict(t)["status"] == "Insufficient" for t in ("", "???", "zzzkq fqzx"))
    assert p.predict("maybe wrong verdict or login issue")["manual"]
    model["threshold"] = 0.99
    activate(save(1), tmp_path)
    rollback(tmp_path)
    assert registry(tmp_path)[0] == key
    with pytest.raises(ValueError):
        activate(save(2), tmp_path)
    (tmp_path / (key + ".json")).write_text("{}")
    assert registry(tmp_path) == ("", {})
    with pytest.raises(ValueError):
        verified("../../outside", tmp_path)


def test_training_vocabulary() -> None:
    pytest.importorskip("sklearn")
    from intelligence.training.fit import pipeline

    rows = generate()
    training = [r for r in rows if r["split"] == "train"]
    v = pipeline("mixed").fit(
        [r["raw_redacted_text"] for r in training], [r["primary_label"] for r in training]
    )
    vocab = v["features"].transformer_list[0][1].vocabulary_
    held = {
        t for r in rows if r["split"] == "validation" for t in tokens(r["raw_redacted_text"])
    }
    assert held - set(vocab) and set(vocab).issuperset(
        {t for r in training for t in tokens(r["raw_redacted_text"])}
    )
