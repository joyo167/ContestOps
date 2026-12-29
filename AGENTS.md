# ContestOps engineering instructions

## Before making changes

- Read [README.md](README.md), the [roadmap](docs/engineering/roadmap.md), [progress tracker](docs/engineering/progress.md), [contributing guide](CONTRIBUTING.md) and the product, architecture, design and decision documents relevant to the task.
- Follow the phase and scope explicitly authorized by the current task and external planning workflow. A roadmap entry or empty directory does not authorize implementation.
- Inspect the working tree and preserve unrelated user work. Keep changes scoped and reviewable.
- Preserve established architecture unless explicitly instructed to reconsider it. Distinguish accepted constraints, proposals, experiments and implemented behavior.

## Engineering boundaries

- Prefer reproducible changes with testable outcomes. Use small synthetic examples and keep real data separate.
- Never disclose credentials, secrets or private participant data in files, logs, prompts or reports.
- Never modify the external RTL Judge repository without explicit authorization. The initial integration is read-only.
- Preserve human authority over contest decisions. AI must never change official results. Keep manual investigation usable without inference.
- Never provision cloud infrastructure unless the current task explicitly authorizes it. Never activate paid services. Preserve the ₹0 personal spending limit.

## Before finishing

- Run relevant checks and review changed files. Never fabricate measurements, evidence, test runs or successful outcomes.
- Update affected documentation and progress records. Leave learning unverified until the external teaching workflow confirms it.
- Report changed files, checks and results, unverified behavior, limitations and remaining risks.
- Commit and push only when explicitly authorized by the current task. Stage only intended files and never force push.
