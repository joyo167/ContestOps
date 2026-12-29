# Deployment direction

## Local design

Use native processes first. Docker and Docker Compose are the selected later packaging approach. Phase 1 needs only the Python domain and test environment. The diagram shows the eventual local stack on the 8 GB M2, with optional components enabled only when needed.

```mermaid
flowchart TB
    subgraph Local["Local development machine"]
        Browser["Browser and React"] -->|REST polling| API["FastAPI process"]
        Vite["Vite development server"] --> Browser
        API --> DB[("PostgreSQL")]
        Worker["Python worker"] --> DB
        Inputs["Synthetic data"] --> Worker
        Worker --> Model["Optional local inference"]
    end
    Judge["Future read-only judge feed"] --> Worker
```

Keep the database private. Limit pools and worker concurrency using [execution profiles](../engineering/capacity-plan.md#memory-planning-for-8-gb-unified-memory). GitHub Actions starts with domain tests, then expands to migration checks, Playwright journeys, reproducible image builds and evaluation gates. Verify a compatible rollback and rehearse restores before release.

## Proposed future distributed architecture

This is a scaling hypothesis. Process replicas can still share a modular monolith. No topology, managed database, orchestrator or service extraction is approved.

```mermaid
flowchart LR
    Browser["Organizer browser"] --> Entry["HTTPS entry point"]
    Entry --> API["API replicas"]
    API --> DB[("PostgreSQL and jobs")]
    Core["Ingestion and review workers"] --> DB
    Optional["Isolated analysis workers"] --> DB
    Optional --> Inference["Restricted inference runtime"]
    DB --> Backup["Protected backups"]
    API --> Signals["Operational telemetry"]
    Core --> Signals
    Optional --> Signals
```

Compare queue lag, resource isolation, recovery and cost with the local baseline. Phase 10B treats Kubernetes as a bounded experiment against Compose. Production adoption remains open.

## Cloud gate

Microsoft Azure is the selected provider for any future cloud evaluation. Azure for Students is the conditional route. Before any separately authorized provisioning, verify current eligibility, remaining balance, cost protection against personal charges, regional service availability and quotas. Define a bounded workload, cleanup owner, teardown procedure and verification that billable resources are gone. Stay local if any condition is uncertain. No paid subscriptions, billing changes or paid AI dependencies. Personal spend must remain ₹0.

See [ADR 008](../decisions/008-azure.md) and [ADR 009](../decisions/009-containers.md). No deployments have been made.
