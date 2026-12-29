# ContestOps

ContestOps is a planned operations and incident investigation platform for programming contest organizers. It aims to help a team trace a complaint to judge evidence, examine its impact and record a human decision.

**Current status** — Phase 0A — Repository initialization and engineering planning.

This repository contains documentation, repository conventions and empty module directories. There is no application, API, trained model, dashboard, deployment or benchmark yet.

## The problem

When a contestant reports a questionable verdict, the organizer may have to reconcile submission histories, judge events, other complaints and contest policy. A burst of similar complaints can obscure the original evidence. Reviewers need to know what was observed, what remains uncertain and who made the final call.

## Who it is for

- **Contest organizers and coordinators** need a shared account of incidents and their impact.
- **Judges and problem setters** need to compare verdicts and test possible corrections.
- **Support staff and authorized reviewers** need to connect complaints to cases and explain decisions.
- **Platform operators** need to distinguish judge problems from delays or faults inside ContestOps.

## Objectives and planned capabilities

| Objective | Proposed capabilities |
| --- | --- |
| Identify problems early | Read-only judge ingestion, contest monitoring, submission and verdict analytics, anomaly detection |
| Reduce duplicate investigation | Complaint classification, semantic clustering and incident management |
| Make findings inspectable | Versioned evidence, knowledge retrieval, local language models, retrieval-augmented generation (RAG) and Model Context Protocol (MCP) investigation tools |
| Keep organizers in control | Isolated rejudge simulation, evidence-backed recommendations, human review and audit history |
| Understand quality and availability | Machine learning pipelines, neural classification, model evaluation, inference monitoring and infrastructure health |

The first judge integration will be **read-only**. AI must never change official results. Organizers must be able to investigate and review evidence with inference disabled.

## Proposed architecture

A modular monolith would own contest rules and review workflows. A separate worker would run background jobs against the same domain logic. Arrows below indicate the proposed flow of data or work.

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
    UI -->|Human review| API
```

| Area | Proposed technology or approach |
| --- | --- |
| Application | Python and FastAPI with shared domain logic and contracts |
| Interface | React and TypeScript |
| Persistence and jobs | PostgreSQL for relational records, evidence versions and pending work |
| Intelligence | Local ML, retrieval and optional local LLM inference. Models and runtimes are open. |
| Operations | Evaluate Docker and CI first, then Kubernetes experiments and possible Azure hosting |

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

The target development machine is an Apple Silicon MacBook Air M2 with 8 GB unified memory. Personal spending is capped at **₹0**. There are no paid external AI API dependencies. Future Azure for Students credit use requires a separate decision. Phase 0A excludes provisioning, billing changes and service activation.

## Roadmap

| Phase | Focus |
| --- | --- |
| 0 | Product requirements and system design, beginning with the repository foundation |
| 1–3 | Python and scoring, persistence, full-stack workflows, reliable jobs and human review |
| 4–6 | Simulation, anomaly detection, ML, NLP, neural models and clustering |
| 7–9 | Retrieval, local inference, RAG, MCP and constrained investigation agents |
| 10A–10B | Docker, CI, model operations and orchestration experiments |
| 11–12 | Performance, reliability, delivery, Azure evaluation and product validation |

The [full roadmap](docs/engineering/roadmap.md) defines preliminary completion criteria. The [progress tracker](docs/engineering/progress.md) separates implementation, verification and learning.

## Documentation

- Start with the [vision](docs/product/vision.md), [draft requirements](docs/product/requirements.md) and [design principles](docs/design/design-principles.md).
- Review the [development environment](docs/engineering/environment.md), [contribution workflow](CONTRIBUTING.md) and [agent instructions](AGENTS.md) before making changes.
- Use the [learning guide](docs/learning/README.md) to document understanding separately from engineering progress.
