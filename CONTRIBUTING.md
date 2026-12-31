# Contributing to ContestOps

Start with the [current status](README.md), [progress tracker](docs/engineering/progress.md), [requirements](docs/product/requirements.md) and relevant [decisions](docs/decisions/README.md). Implementation scope and architecture changes go through the external planning and review workflow.

## Workflow and branches

1. Confirm the authorized phase, expected outcome and how to verify it. Flag conflicts with an accepted decision before implementing a change.
2. Start a short-lived branch from current `main`, such as `docs/review-requirements` or `fix/verdict-order`. Keep one purpose per branch.
3. Make small, reproducible changes. Stage explicit paths, inspect the complete staged diff and run `git diff --cached --check`.
4. Use Conventional Commits with a concise imperative summary. Examples include `docs: clarify evidence retention questions` and `test(scoring): cover tied submissions`. Explain consequential trade-offs in the body.
5. Open a pull request for review. Keep shared history intact and avoid unrelated formatting or generated files.

## Verification and documentation

- For documentation changes, inspect rendered structure, internal links, diagrams, filenames and the accuracy of status claims. Check ignore rules when adding fixture or artifact paths.
- For console changes follow the [local test guide](docs/engineering/phase-2.md). Run `make contracts` and review changes to the generated types with API changes. Test business rules at the unit level, persistence and adapter boundaries through integration tests, and critical organizer journeys end to end. Cover failure, retries, authorization and inference-off behavior where relevant.
- Record the commands run, results, missing checks and their reasons. For measurements, include workload, hardware, method and units. For Phase 1 changes, run the [locked local checks](docs/engineering/scoring-engine.md#reproduce-the-checks) before pushing.
- Update affected documentation, decision records and [progress](docs/engineering/progress.md) in the same change. Keep proposals, experiments and verified behavior distinct. Only the external teaching workflow verifies learning.

## Pull request checklist

- State the authorized phase, problem, scope and linked requirement or decision.
- Summarize changed behavior and evidence, including failures or checks still pending.
- Explain privacy, reliability and compatibility risks, plus recovery steps where applicable.
- Request review of open decisions and resolve material findings before merging.

## Public repository hygiene

Use only small, clearly labeled, reviewed synthetic examples in [fixtures](fixtures/). Never commit real participant data, judge exports, private logs, credentials, personal paths, model weights or generated indexes. Keep secrets in local, ignored configuration. Check staged content manually even when ignore rules exist.

If a secret is exposed, stop distributing it, notify the responsible maintainer privately and arrange revocation or rotation. Do not paste the value into an issue or pull request. Keep external judge access read-only and stay within the ₹0 spending limit.
