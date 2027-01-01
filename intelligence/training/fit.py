"""Bounded comparison. No test or challenge reads during selection."""

import json
import platform
import resource
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, log_loss
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from intelligence.inference.routing import LABELS, ROOT, Data, LocalRouter, raw, softmax
from intelligence.training.corpus import SEED, VERSION, digest, load, write

SPECS = {
    "majority": {},
    "rules": {},
    "counts": dict(count=True, n=1, df=1),
    "tfidf_nb": dict(n=2, df=2),
    "handbook": dict(n=2, df=2, c=1, balanced=True),
    "svm": dict(n=2, df=2, c=1),
    "unigram": dict(n=1, df=1, c=2, sub=True),
    "mixed": dict(n=2, df=1, c=4, sub=True, chars=True, balanced=True),
    "compact": dict(n=2, df=2, c=2, chars=True, limit=5000),
}


def rss() -> float:
    return round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1024**2 if sys.platform == "darwin" else 1024),
        2,
    )


def pipeline(name: str) -> Pipeline:
    s = SPECS[name]
    args = dict(ngram_range=(1, s["n"]), min_df=s["df"], max_features=s.get("limit"))
    word = (
        CountVectorizer(**args)
        if s.get("count")
        else TfidfVectorizer(sublinear_tf=s.get("sub", False), **args)
    )
    parts = [("word", word)]
    if s.get("chars"):
        parts.append(
            (
                "char",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(3, 5),
                    min_df=2,
                    max_features=s.get("limit", 12000),
                    sublinear_tf=True,
                ),
            )
        )
    classifier = (
        MultinomialNB()
        if name in ("counts", "tfidf_nb")
        else LinearSVC(C=s["c"], random_state=SEED)
        if name == "svm"
        else LogisticRegression(
            C=s["c"],
            max_iter=1000,
            class_weight="balanced" if s.get("balanced") else None,
            random_state=SEED,
        )
    )
    return Pipeline([("features", FeatureUnion(parts, n_jobs=1)), ("model", classifier)])


def export(name: str, p: Pipeline) -> Data:
    classifier = p["model"]
    assert tuple(classifier.classes_) == LABELS
    parts = []
    offset = 0
    for kind, v in p["features"].transformer_list:
        vocab = {k: int(i) for k, i in v.vocabulary_.items()}
        parts.append(
            dict(
                kind=kind,
                vocab=vocab,
                offset=offset,
                max_n=v.ngram_range[1],
                sublinear=getattr(v, "sublinear_tf", False),
                idf=v.idf_.tolist() if hasattr(v, "idf_") else None,
            )
        )
        offset += len(vocab)
    nb = isinstance(classifier, MultinomialNB)
    weights = (classifier.feature_log_prob_ if nb else classifier.coef_).tolist()
    bias = (classifier.class_log_prior_ if nb else classifier.intercept_).tolist()
    return dict(
        name=name,
        parts=parts,
        bias=bias,
        weights=weights,
        temperature=1.0,
        threshold=2.0,
        kind="margin" if name == "svm" else "probability",
    )


def fit(name: str, rows: list[Data]) -> Data:
    texts = [r["raw_redacted_text"] for r in rows]
    labels = [r["primary_label"] for r in rows]
    if name in ("majority", "rules"):
        # Lexicographic tie-break for balanced labels.
        best = max(LABELS, key=labels.count)
        return dict(
            name=name,
            bias=[int(c == best) for c in LABELS],
            weights=[],
            parts=[],
            kind="votes",
            temperature=1.0,
            threshold=2.0,
        )
    p = pipeline(name).fit(texts, labels)
    model = export(name, p)
    assert list(p.predict(texts)) == [LABELS[int(np.argmax(raw(model, t)[0]))] for t in texts]
    if name != "svm":
        scores = []
        truth = []
        for train, hold in GroupKFold(4).split(
            texts, labels, [r["contest_family"] for r in rows]
        ):
            fold = export(
                name, pipeline(name).fit([texts[i] for i in train], [labels[i] for i in train])
            )
            for i in hold:
                scores.append(raw(fold, texts[i])[0])
                truth.append(labels[i])
        losses = [
            (float(log_loss(truth, [softmax(s, t) for s in scores], labels=list(LABELS))), t)
            for t in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
        ]
        model["temperature"] = min(losses)[1]
        model["oof_nll"] = [dict(loss=loss, temperature=t) for loss, t in losses]
    return model


def metrics(model: Data, rows: list[Data]) -> tuple[Data, list[Data]]:
    router = LocalRouter(model, "offline")
    logs = []
    probabilities = []
    for r in rows:
        text = r["raw_redacted_text"]
        pred = router.predict(text)
        scores = raw(model, text)[0]
        actual = r["primary_label"]
        predicted = LABELS[int(np.argmax(scores))]
        if model["kind"] == "probability":
            probabilities.append(softmax(scores, model["temperature"]))
        logs.append(
            dict(
                report=r["report_id"],
                family=r["contest_family"],
                text=text,
                actual=actual,
                guess=predicted,
                wrong=actual != predicted,
                severity=r["severity"],
                **pred,
            )
        )
    y = [r["actual"] for r in logs]
    guess = [r["guess"] for r in logs]
    report = classification_report(
        y, guess, labels=list(LABELS), output_dict=True, zero_division=0
    )
    macro = report["macro avg"]
    result = dict(
        accuracy=float(np.mean([x == y1 for x, y1 in zip(y, guess, strict=True)])),
        precision=macro["precision"],
        recall=macro["recall"],
        f1=macro["f1-score"],
        weighted=report["weighted avg"]["f1-score"],
        classes={k: report[k] for k in LABELS},
        matrix=confusion_matrix(y, guess, labels=list(LABELS)).tolist(),
        median_ms=float(np.median([r["ms"] for r in logs])),
        p95_ms=float(np.percentile([r["ms"] for r in logs], 95)),
        high_misses=sum(r["wrong"] and r["severity"] == "High" for r in logs),
    )
    if probabilities:
        result["nll"] = float(log_loss(y, probabilities, labels=list(LABELS)))
        conf = np.max(probabilities, axis=1)
        bins = np.minimum(9, (conf * 10).astype(int))
        ok = np.array([not r["wrong"] for r in logs])
        result["ece"] = float(
            sum(abs(np.sum(conf[bins == i] - ok[bins == i])) for i in range(10)) / len(rows)
        )
    return result, logs


def selective(logs: list[Data], threshold: float) -> Data:
    accepted = [r for r in logs if not r["manual"] and r["score"] >= threshold]
    errors = [r for r in accepted if r["wrong"]]
    return dict(
        threshold=threshold,
        count=len(accepted),
        coverage=len(accepted) / len(logs),
        manual=1 - len(accepted) / len(logs),
        incorrect=len(errors) / len(accepted) if accepted else None,
        accuracy=1 - len(errors) / len(accepted) if accepted else None,
        high_errors=sum(r["severity"] == "High" for r in errors),
        errors=[r["report"] for r in errors],
        abstention={
            c: 1
            - sum(r["actual"] == c for r in accepted)
            / max(1, sum(r["actual"] == c for r in logs))
            for c in LABELS
        },
    )


def source() -> str:
    base = Path(__file__).parents[1]
    return digest(
        [
            (name, (base / name).read_text())
            for name in (
                "training/fit.py",
                "training/corpus.py",
                "training/scenarios.txt",
                "inference/routing.py",
                "evaluation/routing.py",
            )
        ]
    )


def train() -> None:
    training = load("train")
    validation = load("validation")
    manifest = json.loads((ROOT / "manifest.json").read_text())
    for rows, split in ((training, "train"), (validation, "validation")):
        if digest(rows) != manifest["hashes"][split]:
            raise ValueError("Partition mismatch")
    models = {}
    results: dict[str, Data] = {}
    for name in SPECS:
        start = perf_counter()
        model = fit(name, training)
        seconds = perf_counter() - start
        result, _ = metrics(model, validation)
        _, logs = metrics(model | dict(threshold=0.0), validation)
        curve = [selective(logs, i / 100) for i in range(40, 96, 5)]
        eligible = [
            s
            for s in curve
            if s["count"] >= 20 and s["incorrect"] <= 0.1 and not s["high_errors"]
        ]
        model["threshold"] = eligible[0]["threshold"] if eligible else 2.0
        results[name] = result | dict(
            train_s=seconds,
            peak_mib=rss(),
            size=len(json.dumps(model).encode()),
            curve=curve,
            operating=selective(logs, model["threshold"]),
        )
        models[name] = model
        print(name, round(result["f1"], 4), model["threshold"], rss())
    selected = max(results, key=lambda k: results[k]["f1"])
    bundle = dict(
        format=1,
        labels=LABELS,
        models=models,
        selected=selected,
        validation=results,
        config=SPECS,
        source=source(),
        manifest=manifest,
        dataset=VERSION,
        seed=SEED,
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        trained=datetime.now(UTC).isoformat(),
        python=platform.python_version(),
        dependencies={
            k: version(k) for k in ("numpy", "scipy", "pandas", "matplotlib", "scikit-learn")
        },
    )
    write("freeze.json", bundle)
    write("freeze.sha", digest(bundle))
    print("Frozen", selected, digest(bundle))
