# Database design

The [Phase 4 replay tables](monitor.md#postgresql-and-api) isolate generated evidence and signal history. The conceptual model below guides the [implemented Phase 3 schema](operations.md#schema-and-write-boundary). Use Psycopg 3 with bounded connection pools per process and explicit versioned SQL migrations when persistence is authorized. The [Phase 2 schema](phase-2-schema.md) implements the evidence and private simulation subset.

## Advisory routing history

[Migration 006](../../database/migrations/006_routing.sql) adds the classify job and routing_events. The composite receipt foreign key enforces contest scope. Each append increments a receipt revision under the contest lock. The worker records a unique job reference, input digest, full model version, measured inference duration, score type, alternatives, abstention status and feature contributions in a prediction event. Director events carry the actor and reviewed category or a deferral. A new prediction leaves previous reviews intact. The request receipt, director event or queued job and audit entry share the existing command transaction. Worker completion uses the lease guard and rechecks director authority on explicit reclassification.

## Evidence and review relationships

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : holds
    CONTEST ||--o{ MEMBERSHIP : scopes
    CONTEST ||--o{ PROBLEM : includes
    MEMBERSHIP ||--o{ ATTEMPT : submits
    PROBLEM ||--o{ ATTEMPT : receives
    ATTEMPT ||--o{ VERDICT_REVISION : retains
    CONTEST ||--o{ SNAPSHOT : freezes
    SNAPSHOT ||--o{ SNAPSHOT_MEMBER : includes
    VERDICT_REVISION ||--o{ SNAPSHOT_MEMBER : pins
    SNAPSHOT ||--o{ SIMULATION : anchors
    SIMULATION ||--o{ CANDIDATE_RESULT : proposes
    SNAPSHOT_MEMBER ||--o{ CANDIDATE_RESULT : identifies
    SIMULATION ||--o{ SCORE_ROW : compares
    SIMULATION ||--o| DECISION : receives
    MEMBERSHIP ||--o{ DECISION : authorizes
    DECISION ||--|{ AUDIT_RECORD : documents
```

The diagram focuses on scoring. The following ownership rules include the surrounding records.

| Owner | Conceptual tables and relationships |
| --- | --- |
| Identity | Users have contest memberships. Memberships bind contest-specific roles. Keep participant identities, setter problem assignments, reviewer read grants and director decision permissions distinct under the [permissions matrix](../product/requirements.md#permissions-matrix). Synthetic players use synthetic identities. |
| Contest catalog | Contests own clock and epoch. Problems belong to a contest and link to statement versions. |
| Ingestion | Events retain scoped source ID, source and capture times and provenance. Attempts reference a participant membership and problem. Each verdict revision belongs to one attempt and links to its source event. |
| Case management | Private complaints and their receipts reference the submitting participant membership. Match receipt reads on contest and owner. Complaint-incident links join many complaints to many incidents without merging originals. |
| Snapshot owner | Snapshots pin contest, policy, time boundary and epoch. Snapshot membership identifies each attempt and exact revision once, including unresolved state where applicable. |
| Simulator | A simulation version belongs to a snapshot and correction scope. Candidate results bind affected members. Score rows identify simulation, original or trial side and participant. The active private simulator state reference points to the approved version for that scope, separate from the latest proposal. |
| Review | Decisions reference simulation version, contest director membership, outcome, time and rationale. Append-only audit records link actions to versions, actor and time. |
| Processing | Jobs reference their trigger and durable effect key. Outbox notifications reference committed changes and track delivery separately. |
| Retrieval | Versioned documents own ordered chunks with source spans and inherited access restrictions. |
| Investigation | Investigation runs reference incidents and input versions. Evidence links each claim to scoped revisions, trace spans, simulation rows or document chunks. |
| ML | Model experiments pin dataset, split, configuration and artifact identifiers. Predictions reference the experiment and versioned input. Keep weights outside Git. |

## Integrity and concurrency

- Give every row a primary key. For contest-owned records, expose a unique pair of contest and local ID for composite foreign keys. Use the same contest on both sides of links. Bind revision references to the correct attempt and candidates to members of the simulation's own snapshot. Enforce uniqueness of source events, revision numbers, snapshot attempts and candidate attempts within scope.
- Normalize shared facts and many-to-many links. Store flexible source metadata in validated, size-limited JSONB. Keep identities, permissions, verdict order and constraints relational. Select indexes from query plans and measured write costs for incident history, revision lookup and eligible jobs.
- Ingest an event, append any new revision, update the relevant input epoch and enqueue work in one transaction. Deduplicate exact retries. Quarantine incompatible duplicates. Freeze explicit membership under a consistent read of the epoch and rows. Never reconstruct past membership from current verdicts.

## Atomic decision transaction

- For competing writes, acquire short-lived locks in a consistent order across paths. Start with contest scope, then relevant membership and incident, then simulation and its active private state reference, with stable key order within a group. Coordinate permission and evidence changes through the same scope. Reserve pool capacity for interactive writes. Release connections before network calls or inference.
- Under lock, recheck contest director membership and current permission for this operation and resource. Check the scoped idempotency key and payload. Return an identical committed receipt without repeating effects. Reject changed intent under the same key.
- For a new approval or rejection, require a rationale, complete evidence, exact candidate coverage and an eligible simulation. Use the epoch as an optimistic freshness check. Compare the submitted snapshot, epoch, policy, evidence versions, candidate version, simulation version and expected active reference against current state. Enforce one terminal decision per simulation version with a unique constraint. Reopening requires a new version.

Commit all applicable writes in **one PostgreSQL transaction** under those locks.

| Write | Required effect |
| --- | --- |
| Simulation state transition | Mark the exact proposal version approved or rejected. |
| Active private simulator state reference | On approval, point to the approved version in the same scope. Rejection leaves the existing reference unchanged. |
| Human decision | Record the contest director, outcome, rationale, time and reviewed versions. |
| Audit entry | Append the actor and before/after state references linked to this decision. |
| Idempotency receipt | Bind the scoped key and payload fingerprint to the committed outcome. |
| Transactional outbox entry | Enqueue the applicable notification with a stable delivery key. |

Roll back all writes on any error, including a failed reference update. An invalid request records neither approval nor rejection. On uncertain acknowledgement, reconcile by key before retrying. Dispatch only committed outbox entries through [duplicate-safe jobs](background-processing.md).

See [snapshot rules](../product/scoring-specification.md#freeze-the-inputs) and [ADR 013](../decisions/013-approval.md).
