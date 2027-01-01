"""Ephemeral CI fixture. Never reads final or challenge examples."""

import json

from intelligence.inference.routing import LABELS, ROOT, activate, checksum, infer
from intelligence.training.corpus import load
from intelligence.training.fit import fit, metrics, selective


def smoke() -> None:
    if (ROOT / "active.json").exists():
        raise RuntimeError("Refusing to replace an active local model.")
    models = {}
    validation = {}
    for name in ("handbook", "mixed"):
        model = fit(name, load("train"))
        model["threshold"] = 0.75
        models[name] = model
        result, logs = metrics(model, load("validation"))
        result["operating"] = selective(logs, 0.75)
        validation[name] = result
    blob = json.dumps(
        dict(
            format=1,
            labels=LABELS,
            dataset="CI smoke",
            selected="mixed",
            models=models,
            validation=validation,
        )
    ).encode()
    key = checksum(blob)
    (ROOT / (key + ".json")).write_bytes(blob)
    activate(key)
    assert infer("submission pending in worker queue")["category"] == "Execution"
    assert infer("??")["manual"]


if __name__ == "__main__":
    smoke()
