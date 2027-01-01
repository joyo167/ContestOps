# Engineering roadmap

Version labels are planned milestones. No application release has shipped. Each phase requires its own authorization. Completion criteria are preliminary and refer to future evidence. External teaching coverage and demonstrated understanding are tracked separately. See [progress](progress.md) for actual status.

## Phase 0 — Product requirements and system design

- **Learn** how to turn organizer needs into testable requirements, identify trust boundaries and document trade-offs.
- **Engineer** the repository foundation in 0A. In subsequent planning, define the first investigation, scoring semantics, data permissions and failure behavior.
- **Deliver** a repository map, vision, requirements, architecture, decision records, design principles and reviewed acceptance scenarios.
- **Completion criteria** — Engineering reviewers can trace a representative incident from read-only input to a private contest director decision, identify unresolved assumptions and agree on the scope of Phase 1. Repository validation alone does not complete Phase 0.

## Phase 1 — Deterministic scoring and evidence

- **Learn** Python types, collections, pure functions, testing, ordering and scoring rules.
- **Engineer** the [Phase 1 contract](phase-1-plan.md) using the synthetic policy. Calculate both full boards and explain the trace divergence without AI.
- **Deliver** pure Python rules, worked evidence, synthetic examples, Pytest checks and initial GitHub Actions CI.
- **Completion criteria** — Hand-calculated outcomes agree with tests for ties, penalties, repeated submissions and verdict changes under the selected rules.

## Phase 2 — v0.1, first full-stack application

- **Learn** relational modeling, transactions, migrations, HTTP contracts and typed client state.
- **Engineer** a vertical slice from synthetic observations through PostgreSQL and the REST API to [Incident Detail](../design/design-principles.md#first-end-to-end-interface).
- **Deliver** reviewed migrations, synthetic seeds, documented endpoints, a web view, integration checks and a Playwright journey.
- **Completion criteria** — A clean local setup can load a fixture, display matching results and handle empty and invalid inputs predictably.

## Phase 3 — v0.2, reliable operations and human review

- **Learn** idempotency, concurrency, retry policies, access control and audit semantics.
- **Engineer** recoverable imports, evidence versioning and authorized incident review.
- **Deliver** worker processing, case history, review controls and recovery tests.
- **Completion criteria** — Duplicate delivery and interrupted work preserve a single logical effect. Denied requests leave the simulator unchanged. Contest director decisions commit atomically and can be reconstructed without AI.

## Phase 4 — Contest simulator and statistical anomaly detection

The [implemented lab and results](phase-4.md) document the local milestone, synthetic limits and accepted Phase 4 scope.

- **Learn** event simulation, distributions, baselines and false positives.
- **Engineer** a synthetic event stream and explainable signals for unusual patterns. Reuse Phase 1 score simulation independently of detection.
- **Deliver** a seeded simulator, labeled cases, detection rules and a report of misses and false alarms.
- **Completion criteria** — Replaying a seed reproduces expected events. Reviewers can follow each alert to its inputs and distinguish simulated outcomes from source records.

## Phase 5 — Classical machine learning and NLP

The [local implementation](phase-5.md) and [comparison](routing-results.md) await external review. The complaint benchmark is frozen for future authorized comparisons.

- **Learn** text features, supervised classification, data leakage, class imbalance and evaluation.
- **Engineer** a reproducible complaint classification baseline using approved data.
- **Deliver** dataset documentation, split rules, training and evaluation workflows and error analysis.
- **Completion criteria** — Rerun evaluation on held-out examples, compare with a simple baseline and explain errors by class and data source.

## Phase 6 — v0.3, neural classification and semantic clustering

- **Learn** neural classification, embeddings, similarity measures and clustering failure modes.
- **Engineer** experiments for complaint classification and grouping related reports within the local memory budget.
- **Deliver** candidate models, a cluster inspection workflow and comparative evaluation notes.
- **Completion criteria** — Compare against Phase 5, inspect false merges and splits, record resource usage and justify retaining or rejecting each approach.

## Phase 7 — Information retrieval

- **Learn** indexing, lexical and semantic search, ranking and relevance judgments.
- **Engineer** access-scoped retrieval over versioned evidence and approved knowledge.
- **Deliver** an indexed sample corpus, query set, relevance labels and retrieval evaluation.
- **Completion criteria** — Measure ranking quality on reviewed queries, resolve results to exact versions and test access denial, updates and empty results.

## Phase 8 — LLM inference and RAG

- **Learn** local inference limits, context selection, grounding, abstention and prompt injection risks.
- **Engineer** optional draft recommendations grounded in retrieved material.
- **Deliver** a local inference experiment, a citation review set, resource observations and a fallback path.
- **Completion criteria** — Check claim support, conflicting evidence and unsupported questions. Demonstrate review with inference off and document whether local execution is feasible.

## Phase 9 — v0.4, MCP and AI investigation agents

- **Learn** tool contracts, permission boundaries, step limits and trace evaluation.
- **Engineer** bounded investigation tasks using explicitly allowed read-only MCP tools.
- **Deliver** a tool catalog, scoped agent workflow, trace samples and misuse tests.
- **Completion criteria** — Replay investigations, verify citations and termination, and show that unauthorized reads, judge writes and automated approvals are denied.

## Phase 10A — v0.5, Docker, CI, MLOps and LLMOps

- **Learn** image construction, reproducible checks, artifact lineage and model regression evaluation.
- **Engineer** repeatable Docker Compose packaging and expanded GitHub Actions CI with data, model, prompt and evaluation version tracking.
- **Deliver** container definitions, automated checks, evaluation reports and rollback instructions.
- **Completion criteria** — Reproduce a clean build and test run, trace a result to its inputs and demonstrate that a known regression is flagged.

## Phase 10B — Kubernetes and orchestration experiments

- **Learn** scheduling, resource requests, probes, service discovery and rollout behavior.
- **Engineer** a bounded local orchestration experiment and compare it with simpler container operation.
- **Deliver** experimental manifests, recovery observations, resource measurements and an adoption recommendation.
- **Completion criteria** — Document restart and rollout behavior, cleanup and overhead. A decision to defer production adoption is a valid outcome.

## Phase 11 — Performance, reliability, CD and Azure delivery

- **Learn** load modeling, recovery objectives, continuous delivery (CD), rollback and cloud cost controls.
- **Engineer** representative workload tests, failure drills, a delivery path and a conditional Azure feasibility assessment.
- **Deliver** reproducible measurements, a recovery runbook, a delivery rehearsal and a cost and teardown plan.
- **Completion criteria** — Compare measured behavior with reviewed targets and rehearse restore and rollback. Record a hosting decision consistent with ₹0 personal spend. Use local rehearsals unless cloud work is separately authorized.

## Phase 12 — v1.0 candidate, pilot and public portfolio

- **Learn** user research, outcome evaluation, release readiness and technical communication.
- **Engineer** a bounded pilot to validate the approved organizer workflows and identify priority fixes.
- **Deliver** a synthetic demonstration, review findings, release documentation, limitations and evidence for public claims.
- **Completion criteria** — An engineering reviewer can reproduce the sanitized synthetic demonstration and verify published claims. Authorized contest reviewers can inspect decision history. Resolve privacy and release permissions before publication.
