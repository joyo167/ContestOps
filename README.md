# ContestOps

ContestOps is a planned operations and incident investigation platform for programming contest organizers. It aims to help a team trace a complaint to judge evidence, examine its impact and record a human decision.

**Current status** — External review approved the Phase 0J architecture and Phase 1 contract subject to the [documented clarifications](docs/engineering/progress.md). Phase 1 implementation has not started.

This repository contains documentation, repository conventions and empty module directories. There is no application, API, trained model, dashboard, deployment or benchmark yet.

## Start with one case

Why does changing one verdict save Ada 40 penalty minutes without adding a solve? Follow the [seven-attempt investigation](docs/product/reference-scenario.md), check the [scoring rules](docs/product/scoring-specification.md), then read the [Phase 1 contract](docs/engineering/phase-1-plan.md). This deterministic simulation comes before statistical detection and AI.

## The problem

When a contestant reports a questionable verdict, the organizer may have to reconcile submission histories, judge events, other complaints and contest policy. A burst of similar complaints can obscure the original evidence. Reviewers need to know what was observed, what remains uncertain and who made the final call.

## Who it is for

- **Contest organizers and coordinators** need a shared account of incidents and their impact.
- **Participants** need to submit private complaints and find their own receipts.
- **Problem setters** investigate assigned problems and propose corrections.
- **Reviewers** inspect authorized evidence and history. Only **contest directors** can approve or reject eligible private simulations.
- **Platform operators** need to distinguish judge problems from delays or faults inside ContestOps.

## Objectives and planned capabilities

| Objective | Proposed capabilities |
| --- | --- |
| Identify problems early | Read-only judge ingestion, contest monitoring, submission and verdict analytics, anomaly detection |
| Reduce duplicate investigation | Complaint classification, semantic clustering and incident management |
| Make findings inspectable | Versioned evidence, knowledge retrieval, local language models, retrieval-augmented generation (RAG) and Model Context Protocol (MCP) investigation tools |
| Keep organizers in control | Isolated rejudge simulation, evidence-backed recommendations, human review and audit history |
| Understand quality and availability | Machine learning pipelines, neural classification, model evaluation, inference monitoring and infrastructure health |

Development begins with synthetic data. The first RTL Judge integration will be **read-only**. ContestOps must never execute participant programs or automatically change official results. The [permissions matrix](docs/product/requirements.md#permissions-matrix) limits AI agents to investigation and recommendations and public visitors to sanitized synthetic demonstrations. Organizers must be able to investigate and review evidence with inference disabled.

## Selected architecture

The modular monolith design separates the API and background worker while sharing Python domain and application logic. Arrows show planned flows of data or work.

```mermaid
flowchart LR
    Judge["RTL Judge"] -->|Read only| Adapter["Judge adapter"]
    Adapter --> Worker["Background worker"]
    Simulator["Synthetic simulator"] -->|Isolated runs| Worker
    Worker -->|Versioned evidence| DB[("PostgreSQL")]
    DB -->|Pending jobs| Worker
    Worker -->|Scoped inputs| AI["Optional local retrieval and inference"]
    AI -->|Draft findings| Worker
    DB -->|Case history| API["Modular API"]
    API -->|Reviews and audit events| DB
    API -->|Evidence and recommendations| UI["Web workspace"]
    UI -->|Contest director decision| API
```

| Area | Initial design and evaluation scope |
| --- | --- |
| Application | FastAPI REST API with Pydantic validation and injected adapters |
| Interface | React, TypeScript and Vite with initial dashboard polling |
| Persistence and jobs | PostgreSQL, Psycopg 3, versioned SQL migrations and durable database jobs |
| Intelligence | Local ML, retrieval and optional local LLM inference. Models and runtimes are open. |
| Operations | Pytest, Playwright, GitHub Actions and later Docker Compose packaging. Kubernetes is experimental. |

Redis, pgvector, microservices and managed databases are optional. See the [architecture overview](docs/architecture/overview.md) and [decision records](docs/decisions/README.md) for trade-offs and decision status.

## Repository map

Directories describe ownership. A directory does not imply a separate deployment.

| Location | Intended contents |
| --- | --- |
| [apps](apps/) | API, web client and worker entry points |
| [packages](packages/) | Domain rules and shared contracts |
| [intelligence](intelligence/) | Datasets, experiments, training, inference, retrieval, agents, MCP and evaluation |
| [database](database/) | Migrations, seeds and queries |
| [integrations](integrations/) | Controlled RTL Judge adapter and simulator |
| [infrastructure](infrastructure/) | Docker, Kubernetes and Azure work |
| [fixtures](fixtures/) | Small, reviewed synthetic examples |
| [tests](tests/) | Unit, integration, end-to-end and performance checks |
| [scripts](scripts/) and [workflows](.github/workflows/) | Local utilities and future automation |
| [docs](docs/) | Product, design, architecture, decisions, engineering and learning |

## Development principles

Work locally in small, reproducible steps. Test observable behavior, record evidence and label proposals and experiments clearly. Keep participant data private and synthetic examples separate from real data.

The target development machine is an Apple Silicon MacBook Air M2 with 8 GB unified memory. Personal spending is capped at **₹0**. There are no paid external AI API dependencies. Microsoft Azure is the selected cloud provider. Future student-credit experiments require [authorization and cost checks](docs/architecture/deployment.md#cloud-gate). No paid subscriptions or billing changes.

## Roadmap

| Phase | Focus |
| --- | --- |
| 0 | Product requirements and system design, beginning with the repository foundation |
| 1–3 | Deterministic scoring and evidence, persistence, full-stack workflows, reliable jobs and human review |
| 4–6 | Contest traffic simulation, statistical anomaly detection, ML, NLP, neural models and clustering |
| 7–9 | Retrieval, local inference, RAG, MCP and constrained investigation agents |
| 10A–10B | Docker, CI, model operations and orchestration experiments |
| 11–12 | Performance, reliability, delivery, Azure evaluation and product validation |

The [full roadmap](docs/engineering/roadmap.md) defines preliminary completion criteria. The [progress tracker](docs/engineering/progress.md) separates implementation, verification and learning.

## Documentation

- Start with the [vision](docs/product/vision.md), [requirements](docs/product/requirements.md) and [design principles](docs/design/design-principles.md).
- Follow the [architecture index](docs/architecture/overview.md) for workflows and failure handling. Check the [capacity plan](docs/engineering/capacity-plan.md) for synthetic estimates and proposed targets.
- Review the [development environment](docs/engineering/environment.md), [contribution workflow](CONTRIBUTING.md) and [agent instructions](AGENTS.md) before making changes.
- Use the [learning guide](docs/learning/README.md) to document understanding separately from engineering progress.
