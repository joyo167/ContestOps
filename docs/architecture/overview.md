# Proposed architecture

**Planning status** — No runtime components have been implemented. Technology choices below are proposals unless marked as constraints in the [decision index](../decisions/README.md).

## Shape and responsibilities

Start with a modular monolith and a separate worker process. Both would use the same domain rules and versioned contracts. Keep synchronous review operations independent of lengthy imports, simulations and inference.

| Proposed component | Responsibility | Boundary |
| --- | --- | --- |
| React and TypeScript web client | Display contest activity, evidence and review controls | No judge credentials or authority to enforce permissions |
| Python and FastAPI application | Authenticate requests, enforce scope, serve case history and record human decisions | Validate each action on the server |
| Domain and contracts packages | Define scoring semantics, incident transitions and data exchange formats | Keep framework and judge details outside core rules |
| Python worker | Claim background jobs, import observations and run bounded analyses | Use retry-safe operations and separate privileges from reviewers |
| RTL Judge adapter | Translate allowed source fields and retain source identifiers | Read-only. Treat external content as untrusted |
| Simulator | Produce reproducible synthetic events and hypothetical outcomes | Isolate generated runs from official observations |
| PostgreSQL | Persist relational state, evidence versions, jobs and audit history | Control access by contest and role |
| ML, retrieval and local inference modules | Rank, group or summarize scoped evidence and return draft findings | Optional. No review or judge-write capability |

## Proposed investigation flow

```mermaid
sequenceDiagram
    participant J as Judge adapter
    participant W as Worker
    participant D as PostgreSQL
    participant A as Application
    participant H as Human reviewer
    W->>J: Request permitted observations
    J-->>W: Return source events
    W->>D: Store evidence versions and import progress
    H->>A: Open incident
    A->>D: Request scoped evidence
    D-->>A: Return versions and freshness
    A-->>H: Show case and any available suggestions
    H->>A: Submit decision and rationale
    A->>D: Record authorized review and audit event together
    D-->>A: Confirm commit
    A-->>H: Show recorded decision
```

1. Normalize allowed observations. Preserve source identity, source time when available, capture time and provenance. Deduplicate repeat deliveries and retain changed versions.
2. Link complaints and incidents to specific evidence versions. A new verdict should flag affected cases for review without rewriting earlier findings.
3. If enabled, run analysis against scoped inputs in the background. Store derived findings separately with references to inputs and method versions. A rejudge simulation would use its own run identity.
4. Verify reviewer permissions and check for intervening changes before saving a disposition. Keep official contest actions outside this flow.

## Trust boundaries

- **Judge to adapter** — Limit read access and validate payloads. Quarantine malformed events and expose coverage gaps. No change to the external judge repository is required.
- **Browser to application** — Treat client-supplied identifiers as untrusted. Check access before returning evidence, retrieving related text or accepting review actions.
- **Application to worker and storage** — Pass scoped references, minimize sensitive copies and limit worker access. Keep synthetic and real records distinguishable throughout import, retrieval and evaluation.
- **Evidence to models and tools** — Treat embedded instructions as data. Enforce tool permissions outside the model, check citation visibility and record tool use. A recommendation cannot authorize an action.

## Failure considerations

| Failure | Proposed behavior |
| --- | --- |
| Judge unavailable or events arrive out of order | Display last successful import and gaps. Resume from a validated checkpoint and reconcile older events. |
| Worker stops after writing results | Reclaim expired work with bounded retries. Deduplicate effects and surface exhausted jobs for inspection. |
| Database unavailable | Report unavailable reads or unconfirmed writes. Reconcile uncertain outcomes before retrying a review. |
| Concurrent decisions or changed evidence | Detect stale versions and ask the reviewer to inspect the newer state. |
| Model timeout, memory pressure or missing citations | Stop optional work, mark suggestions unavailable or unsupported and preserve manual review. |

## Scaling questions

First measure import lag, database contention, query time and peak memory with representative synthetic contests. Evaluate indexes, batching and bounded worker concurrency before adding services. Consider Redis only for demonstrated coordination or caching needs, pgvector for measured retrieval requirements and service extraction for independently constrained workloads. A managed database or Kubernetes deployment would need cost, reliability and operational evidence.

See [background processing](../decisions/005-background-processing.md), [local inference](../decisions/006-local-inference.md) and the [roadmap](../engineering/roadmap.md) for evaluation plans.
