# Components and module ownership

The API and worker are separate entry points to the same Python application. Arrows indicate calls or dependencies. Concrete adapters satisfy interfaces owned by use cases.

```mermaid
flowchart TB
    Web["React and TypeScript via Vite"] -->|REST| API["FastAPI and Pydantic"]
    API --> Cases["Shared Python use cases"]
    Worker["Worker process"] --> Cases
    Cases --> Domain["Pure domain rules"]
    Cases --> Ports["Injected interfaces"]
    Ports --> Store["Psycopg 3"]
    Store --> DB[("PostgreSQL")]
    Ports --> Inputs["Synthetic and read-only judge adapters"]
    Ports --> Analysis["Optional ML and local inference"]
```

## Four layers

1. **Presentation** — The React client polls for aggregate views. FastAPI validates requests and responses with Pydantic. Translate boundary representations to domain values. Keep permissions server-side.
2. **Application use cases** — Coordinate actor scope, repositories, transaction boundaries, clocks and jobs. API commands and worker handlers call the same operations with distinct privileges.
3. **Domain rules** — Own scoring, affected-set completeness, evidence validity and legal decision transitions. Pure Python must remain independent of FastAPI, database drivers, React, Docker, Azure and LLM runtimes.
4. **Infrastructure adapters** — Implement storage, read-only imports, simulator input, notifications and model access. Inject dependencies at process startup so tests can supply deterministic clocks, in-memory stores and failing adapters.

## Responsibility map

Modules own behavior and writes. A caller requests a use case rather than editing another module's records. These are logical boundaries inside one repository.

| Module | Responsibility and output |
| --- | --- |
| Identity and authorization | Contest membership, receipt ownership, problem assignments and [role and resource checks](../product/requirements.md#permissions-matrix) |
| Contests and problems | Contest clock, problem versions and applicable policy |
| Attempts and verdict history | Normalize observations, preserve revisions and freeze membership |
| Complaint intake | Accept private participant reports and restrict receipts to their owners |
| Incidents | Link complaints, timeline entries and investigation state |
| Analytics and anomaly detection | Compute descriptive aggregates and later flag statistical deviations |
| ML classification | Suggest complaint labels with model provenance |
| Semantic clustering | Propose related groups and preserve manual corrections |
| Document retrieval | Index versioned chunks and return authorized passages |
| AI investigations | Coordinate bounded tools and produce verifiable draft claims |
| Rejudge simulation | Validate supplied candidate outcomes and calculate complete score differences |
| Human review | Expose scoped read-only history to reviewers. Reserve private approval and rejection for eligible contest directors. |
| Audit records | Append actor, reason, outcome and evidence references |
| Jobs and event processing | Deduplicate delivery, claim work, retry and dispatch committed notifications |

Exercise pure rules with Pytest, test adapter contracts against real dependencies in later integration work and use Playwright for future browser workflows. See [ADR 003](../decisions/003-modular-monolith.md) and [Phase 1 locations](../engineering/phase-1-plan.md).
