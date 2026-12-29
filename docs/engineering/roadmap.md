# Engineering roadmap

This is a proposed sequence for review. Each phase requires its own authorization. Completion criteria are preliminary and refer to future evidence. Learning is verified separately through the external teaching workflow. See [progress](progress.md) for actual status.

## Phase 0 — Product requirements and system design

- **Learn** how to turn organizer needs into testable requirements, identify trust boundaries and document trade-offs.
- **Engineer** the repository foundation in 0A. In subsequent planning, define the first investigation, scoring semantics, data permissions and failure behavior.
- **Deliver** a repository map, vision, requirements, architecture, decision records, design principles and reviewed acceptance scenarios.
- **Completion criteria** — Reviewers can trace a representative incident from read-only input to human disposition, identify unresolved assumptions and agree on the scope of Phase 1. Repository validation alone does not complete Phase 0.

## Phase 1 — Python and scoring fundamentals

- **Learn** Python types, collections, pure functions, testing, ordering and scoring rules.
- **Engineer** deterministic scoring logic for an approved contest format using small synthetic examples.
- **Deliver** a scoring specification, reference examples, Python implementation and unit tests.
- **Completion criteria** — Hand-calculated outcomes agree with tests for ties, penalties, repeated submissions and verdict changes under the selected rules.

## Phase 2 — Database and initial full-stack application

- **Learn** relational modeling, transactions, migrations, HTTP contracts and typed client state.
- **Engineer** a vertical slice from synthetic observations through storage and API to a contest view.
- **Deliver** reviewed migrations, synthetic seeds, documented endpoints, a web view and integration checks.
- **Completion criteria** — A clean local setup can load a fixture, display matching results and handle empty and invalid inputs predictably.

## Phase 3 — Reliable processing and human review

- **Learn** idempotency, concurrency, retry policies, access control and audit semantics.
- **Engineer** recoverable imports, evidence versioning and authorized incident review.
- **Deliver** worker processing, case history, review controls and recovery tests.
- **Completion criteria** — Duplicate delivery and interrupted work preserve a single logical effect. Denied reviews leave decisions unchanged. Approved reviews can be reconstructed without AI.

## Phase 4 — Contest simulation and anomaly detection

- **Learn** event simulation, distributions, baselines and false positives.
- **Engineer** repeatable contest scenarios and explainable signals for unusual patterns.
- **Deliver** a seeded simulator, labeled cases, detection rules and a report of misses and false alarms.
- **Completion criteria** — Replaying a seed reproduces expected events. Reviewers can follow each alert to its inputs and distinguish simulated outcomes from source records.

## Phase 5 — Machine learning and NLP

- **Learn** text features, supervised classification, data leakage, class imbalance and evaluation.
- **Engineer** a reproducible complaint classification baseline using approved data.
- **Deliver** dataset documentation, split rules, training and evaluation workflows and error analysis.
- **Completion criteria** — Rerun evaluation on held-out examples, compare with a simple baseline and explain errors by class and data source.

## Phase 6 — Deep learning and semantic clustering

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

## Phase 9 — MCP and AI investigation agents

- **Learn** tool contracts, permission boundaries, step limits and trace evaluation.
- **Engineer** bounded investigation tasks using explicitly allowed read-only MCP tools.
- **Deliver** a tool catalog, scoped agent workflow, trace samples and misuse tests.
- **Completion criteria** — Replay investigations, verify citations and termination, and show that unauthorized reads, judge writes and automated approvals are denied.

## Phase 10A — Docker, CI, MLOps and LLMOps

- **Learn** image construction, reproducible checks, artifact lineage and model regression evaluation.
- **Engineer** repeatable local packaging and continuous integration (CI) with data, model, prompt and evaluation version tracking.
- **Deliver** container definitions, automated checks, evaluation reports and rollback instructions.
- **Completion criteria** — Reproduce a clean build and test run, trace a result to its inputs and demonstrate that a known regression is flagged.

## Phase 10B — Kubernetes and orchestration experiments

- **Learn** scheduling, resource requests, probes, service discovery and rollout behavior.
- **Engineer** a bounded local orchestration experiment and compare it with simpler container operation.
- **Deliver** experimental manifests, recovery observations, resource measurements and an adoption recommendation.
- **Completion criteria** — Document restart and rollout behavior, cleanup and overhead. A decision to defer production adoption is a valid outcome.

## Phase 11 — Performance, reliability, CD and Azure

- **Learn** load modeling, recovery objectives, continuous delivery (CD), rollback and cloud cost controls.
- **Engineer** representative workload tests, failure drills, a delivery path and a conditional Azure feasibility assessment.
- **Deliver** reproducible measurements, a recovery runbook, a delivery rehearsal and a cost and teardown plan.
- **Completion criteria** — Compare measured behavior with reviewed targets and rehearse restore and rollback. Record a hosting decision consistent with ₹0 personal spend. Use local rehearsals unless cloud work is separately authorized.

## Phase 12 — Product validation and portfolio release

- **Learn** user research, outcome evaluation, release readiness and technical communication.
- **Engineer** an end-to-end validation of the approved organizer workflows and address priority gaps.
- **Deliver** a synthetic demonstration, review findings, release documentation, limitations and evidence for public claims.
- **Completion criteria** — A reviewer can reproduce the demonstration, inspect decisions and verify published claims. Resolve privacy and release permissions before publication.
