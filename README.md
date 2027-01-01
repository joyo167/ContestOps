# ContestOps

ContestOps helps programming contest organizers trace a complaint to judge evidence and examine the effect of a possible correction.

**Phase 5 — advisory complaint routing.** The [director inbox](docs/engineering/phase-5.md) suggests complaint topics from synthetic text, preserves manual review and compares classical models offline. The [Live Monitor](docs/engineering/phase-4.md) compares contest activity with recent history and lets a director open an investigation from a statistical signal. Participants can report verdicts, setters can investigate assigned evidence and directors can decide eligible private simulations. PostgreSQL stores durable work, decisions and inbox deliveries. A separate worker runs the existing Python scorer. Live judge integration, neural models and deployment remain outside this milestone.

## Start the console

Use Python 3.13, uv, PostgreSQL 15 binaries, Node, npm and Make. Run from the repository root.

```sh
make install
make dev
```

Open http://127.0.0.1:5173/operations and follow the [private setup and multi-user guide](docs/engineering/phase-3.md). Setup generates owner-only credentials in the ignored project cache. See [authentication, API, lifecycle and recovery](docs/architecture/operations.md).

For the separate public demo, open http://127.0.0.1:5173/ and select Logic Sprint for the original Problem C case. Use `make stop` in another terminal for a clean shutdown. This unauthenticated demo uses synthetic data only. See [setup and testing](docs/engineering/phase-2.md), [schema](docs/architecture/phase-2-schema.md), [REST API](docs/architecture/phase-2-api.md), [interface](docs/design/console.md) and [synthetic interchange](integrations/rtl-judge/README.md).

## Try complaint routing

Follow the [Phase 5 runbook](docs/engineering/phase-5.md) to prepare the optional model and synthetic inbox. Use `make ml-data ml-validate ml-train ml-evaluate ml-eda ml-report ml-activate ml-predict` in order. Start the console and run `.venv/bin/python -m scripts.routing_demo` in a second terminal. Open http://127.0.0.1:5173/operations?view=try as a director and enter invented complaints. This preview creates no receipt. Review the [dataset](docs/engineering/dataset-card.md), [model limitations](docs/engineering/model-card.md) and [measured comparison](docs/engineering/routing-results.md).

## Explore Live Monitor

Open http://127.0.0.1:5173/operations?view=monitor as a synthetic director. Prepare seed 41 with 1,000 participants and advance 25 minutes to inspect the Problem C signal. The separate 40-person reference exercise demonstrates sparse traffic. See the [walkthrough and evaluation](docs/engineering/phase-4.md), [architecture and API](docs/architecture/monitor.md) and [design](docs/design/console.md#live-monitor).

Run `make generate`, `make replay`, `make reference` or `make detect POPULATION=1000 CASE=recovery` from the root. Optional `make eda` installs the locked analysis group. Full evaluation and resource experiments use `make evaluate` and `make measure-monitor`. All data is synthetic. A statistical alert never changes standings.

## Try a custom scenario

Open [Logic Sprint in Custom Scenario mode](http://127.0.0.1:5173/synthetic-1/simulator?mode=custom). Change Ada’s s4 to AC and run the simulation. Her penalty falls from 70 to 30 minutes. Name and save this scenario, reset the editor, then set Ben’s s5 to WA and select the saved scenario under **Compare with**. The server recomputes both boards from the frozen evidence. [Named scenarios](docs/design/console.md#custom-scenarios) last only in this tab. They cannot become trusted corrections or decisions.

## Run the investigation

From the repository root with Python 3.13, run the standard-library demo.

```sh
python3.13 -m scripts.demo
python3.13 -m scripts.demo --json
```

The supplied trial moves Ada to first place and Ben to second. The detector traces disagree at clock five. A separate incomplete trial stops with a missing-result diagnostic. See [setup, tests and engine internals](docs/engineering/scoring-engine.md), [synthetic inputs](fixtures/README.md) and [local performance observations](docs/engineering/performance.md).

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

The diagram describes future application integration. The modular monolith design separates the API and background worker while sharing Python domain and application logic. Arrows show planned flows of data or work.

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
| [apps](apps/) | FastAPI, React and the PostgreSQL worker |
| [packages](packages/) | Implemented scoring, simulation, trace evidence and input contracts |
| [intelligence](intelligence/) | Datasets, experiments, training, inference, retrieval, agents, MCP and evaluation |
| [database](database/) | Migrations, seeds and queries |
| [integrations](integrations/) | Controlled RTL Judge adapter and simulator |
| [infrastructure](infrastructure/) | Docker, Kubernetes and Azure work |
| [fixtures](fixtures/) | Small, reviewed synthetic examples |
| [tests](tests/) | Unit, property, PostgreSQL and API checks. Browser tests live in [apps/web/tests](apps/web/tests/). |
| [scripts](scripts/) and [workflows](.github/workflows/) | Startup, demonstration, performance checks and full-stack CI |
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
