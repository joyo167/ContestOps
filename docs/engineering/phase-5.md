# Phase 5 operator and reproduction guide

Start with [local setup](phase-3.md#setup), Python 3.13, uv and the existing PostgreSQL 15 tooling. Use synthetic text only. From the repository root run the following sequence.

```sh
make install
make ml-data ml-validate
make ml-train
make ml-evaluate
make ml-eda ml-report
make ml-activate ml-predict
make dev
```

In a second terminal run `.venv/bin/python -m scripts.routing_demo` once to enqueue 18 synthetic Logic Sprint reports. The worker populates their suggestions. Repeating the seed leaves existing receipts alone. Open http://127.0.0.1:5173/operations?view=routing and use the generated local director credentials privately. Keep the development database separate from the browser test database.

- **Triage inbox** shows operational counts, review state and individual histories. Compare the original subject and description with the proposed topic. A manual route is possible before inference or while the model is off. Reclassification appends another prediction. Incident links remain explicit actions.
- **Try a complaint** at http://127.0.0.1:5173/operations?view=try accepts new synthetic text. Try a queued submission, then replace it with a password issue. Choose a comparator and inspect changes in the score and features. Clear or edit the text to remove stale output. No receipt is created.
- **Model evaluation** at http://127.0.0.1:5173/operations?view=evaluation shows saved offline results. Change partition to compare model selection with testing and challenge performance.

## Artifact lifecycle

The optional ml dependency group runs under uv with bounded numeric threads. Training reads the training and validation partitions and saves a freeze and digest in ignored `artifacts/routing`. Evaluation-only execution uses `make ml-evaluate ml-report` against that freeze. It verifies the source and test fingerprints and creates a candidate bundle. This command never fits a model. `make ml-activate` atomically replaces the active pointer with the latest local candidate. `make ml-rollback` switches to a previously activated version when present. Keep version files locally. A fresh installation has no previous model. Set CONTESTOPS_ML_DISABLED=1 for both API and worker before startup to exercise manual mode.

The [dataset card](dataset-card.md), [model card](model-card.md), [results](routing-results.md) and [decision](../decisions/019-advisory-routing.md) describe the benchmark. Reuse its manifest and challenge fixtures unchanged for subsequent approved comparisons. Never tune against the published test or challenge results. Reproduce Python checks with `uv sync --locked --group ml`, `make test-db test contracts web-test` and then `make browsers browser` after model activation. CI uses two small training pipelines and validation-only results in an ephemeral registry. The complete comparison runs locally.

The inbox and history are designed for the small local exercise. Filtering and paging happen in the browser. Larger deployments need server-side paging, throughput measurement, privacy review, retention rules and independent evaluation.
