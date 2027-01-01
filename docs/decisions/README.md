# Engineering decisions

Use one numbered record per decision. Copy the [template](000-template.md), choose the next unused number and a descriptive filename, and link the record here. Give each option a fair comparison against the same constraints. Record the source of evidence and any gaps.

- **Accepted constraint** means the project brief requires the stated boundary. It does not approve every implementation detail in the record.
- **Accepted design** selects the initial engineering approach. Implementation and validation require later phases.
- **Proposed** means the choice awaits external review.
- **Experimental** authorizes no deployment. It describes a question for a future, separately approved evaluation.
- **Superseded** marks a historical choice replaced by a linked record.

Phase 0J consolidates the Phase 0A proposals. No design has been validated by application benchmarks. ADR 006 accepts local evaluation only. ADR 008 selects Azure while deployment remains conditional. ADR 009 accepts Docker Compose and leaves Kubernetes experimental.

**2026-12-30 clarification** — External engineering review of `02e4e97` approved the architecture and Phase 1 contract subject to these corrections. ADRs 007, 012, 013 and 014 clarify [role authority](../product/requirements.md#permissions-matrix) and [transaction boundaries](../architecture/database-design.md#atomic-decision-transaction). ADR 015 links the expanded [measurement protocol](../engineering/capacity-plan.md#proposed-measurement-protocol). Original record dates, numbering and statuses are preserved.

Dates identify when records were written. When a decision changes, preserve its history, link the replacement and mark the earlier record superseded. Update the architecture and progress tracker after review.

| Record | Status |
| --- | --- |
| [001 — Monorepo organization](001-monorepo.md) | Accepted constraint |
| [002 — Local-first development](002-local-first.md) | Accepted constraint |
| [003 — Modular monolith architecture](003-modular-monolith.md) | Accepted design |
| [004 — PostgreSQL as primary database](004-postgresql.md) | Accepted design |
| [005 — Database-backed background processing](005-background-processing.md) | Accepted design |
| [006 — Local LLM inference](006-local-inference.md) | Accepted design |
| [007 — Human-controlled contest decisions](007-human-control.md) | Accepted constraint |
| [008 — Azure deployment strategy](008-azure.md) | Proposed |
| [009 — Containerization and Kubernetes evaluation](009-containers.md) | Accepted design |
| [010 — Immutable verdict history and frozen snapshots](010-snapshots.md) | Accepted design |
| [011 — Deterministic scoring and simulation boundaries](011-scoring.md) | Accepted design |
| [012 — API contracts, polling and retry safety](012-api.md) | Accepted design |
| [013 — Transactional human approval and audit history](013-approval.md) | Accepted design |
| [014 — AI evidence verification and tool authorization](014-ai-evidence.md) | Accepted design |
| [015 — Observability and graceful degradation](015-observability.md) | Accepted design |
| [016 — ML evaluation and reproducibility](016-ml-evaluation.md) | Accepted design |
| [017 — Synthetic console and private trial storage](017-local-console.md) | Accepted design |
| [018 — Statistical monitoring and evaluation isolation](018-statistical-monitor.md) | Accepted design |
| [019 — Advisory complaint routing](019-advisory-routing.md) | Proposed |
