# Engineering decisions

Use one numbered record per decision. Copy the [template](000-template.md), choose the next unused number and a descriptive filename, and link the record here. Give each option a fair comparison against the same constraints. Record the source of evidence and any gaps.

- **Accepted constraint** means the project brief requires the stated boundary. It does not approve every implementation detail in the record.
- **Proposed** means the choice awaits external review.
- **Experimental** authorizes no deployment. It describes a question for a future, separately approved evaluation.

Dates identify when records were written. When a decision changes, preserve its history, link the replacement and mark the earlier record superseded. Update the architecture and progress tracker after review.

| Record | Status |
| --- | --- |
| [001 — Monorepo organization](001-monorepo.md) | Accepted constraint |
| [002 — Local-first development](002-local-first.md) | Accepted constraint |
| [003 — Modular monolith architecture](003-modular-monolith.md) | Proposed |
| [004 — PostgreSQL as primary database](004-postgresql.md) | Proposed |
| [005 — Database-backed background processing](005-background-processing.md) | Proposed |
| [006 — Local LLM inference](006-local-inference.md) | Proposed |
| [007 — Human-controlled contest decisions](007-human-control.md) | Accepted constraint |
| [008 — Azure deployment strategy](008-azure.md) | Proposed, conditional on authorization and cost |
| [009 — Containerization and Kubernetes evaluation](009-containers.md) | Proposed containerization, experimental Kubernetes |
