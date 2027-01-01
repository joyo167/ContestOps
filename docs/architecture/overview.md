# Architecture baseline

Phase 0J records the externally reviewed architecture. Phase 1 implements the [standalone Python domain](../engineering/scoring-engine.md). Phase 2 adds a [local synthetic console](../engineering/phase-2.md), [REST API](phase-2-api.md) and [PostgreSQL schema](phase-2-schema.md). Phase 3 implements [private operations and the worker](operations.md). Phase 4 adds [synthetic replay and statistical monitoring](monitor.md). Inference and deployment remain planned. [Decision records](../decisions/README.md) distinguish constraints, selected designs and experiments.

## Follow one investigation

Start with the [Problem C case](../product/reference-scenario.md). A reviewer needs to see exactly where two traces diverge, which statement applies, which attempts could change and how a complete trial changes standings. The deterministic path must work before AI and remain available without it.

| Design question | Where to look |
| --- | --- |
| Who owns each action, and what crosses the judge boundary? | [System context](system-context.md) |
| Which rules are shared between processes? | [Components and modules](component-design.md) |
| What happens on submission, retry and approval? | [REST contracts and sequences](data-flow.md) |
| Which exact verdicts did the reviewer see? | [Database and snapshot design](database-design.md) |
| What if work is interrupted or repeated? | [Background processing](background-processing.md) |
| How can a reviewer verify an AI claim? | [Intelligence architecture](ai-architecture.md) |
| How will outages, access violations and overload be handled? | [Reliability and security](reliability-security.md) |
| Where would components run? | [Deployment options](deployment.md) and [capacity plan](../engineering/capacity-plan.md) |

## Core decisions

A modular monolith shares Python use cases and domain rules between a REST API and a separate background worker. PostgreSQL holds versioned evidence, review history and durable jobs. Keep interactive work separate from expensive imports, simulations and inference. The first full-stack view is **Incident Detail**.

Freeze observations before calculating effects. Preserve source identity, source and capture times, evidence versions and scope. A new verdict may invalidate a pending review without rewriting the earlier case. Proposed outcomes live only in the private simulator. The [permissions matrix](../product/requirements.md#permissions-matrix) separates setter proposals and read-only review from contest director decisions. Only a director can approve or reject an eligible version, using the [atomic decision transaction](database-design.md#atomic-decision-transaction). No execution or write route to the judge exists in this design.

## Scaling questions

Measure import lag, database contention, query plans and peak memory before introducing more infrastructure. Evaluate indexing, batching and bounded concurrency first. External brokers, vector extensions, distributed services, managed databases and production Kubernetes all require separate evidence. See the [roadmap](../engineering/roadmap.md) for sequencing.
