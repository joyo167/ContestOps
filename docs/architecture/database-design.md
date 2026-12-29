# Database design

Conceptual PostgreSQL model only. Use Psycopg 3 with bounded connection pools per process and explicit versioned SQL migrations when persistence is authorized. No schema or migration exists yet.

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
    DECISION ||--|{ AUDIT_RECORD : documents
```

The diagram focuses on scoring. The following ownership rules include the surrounding records.

| Owner | Conceptual tables and relationships |
| --- | --- |
| Identity | Users have contest memberships. A scoped membership binds a participant ID or reviewer role to a contest. Synthetic players use synthetic identities. |
| Contest catalog | Contests own clock and epoch. Problems belong to a contest and link to statement versions. |
| Ingestion | Events retain scoped source ID, source and capture times and provenance. Attempts reference a participant membership and problem. Each verdict revision belongs to one attempt and links to its source event. |
| Case management | Complaints retain reporter scope and evidence. Complaint-incident links join many complaints to many incidents without merging originals. |
| Snapshot owner | Snapshots pin contest, policy, time boundary and epoch. Snapshot membership identifies each attempt and exact revision once, including unresolved state where applicable. |
| Simulator | A simulation version belongs to a snapshot and correction scope. Candidate results bind affected members. Score rows identify simulation, original or trial side and participant. |
| Review | Decisions reference simulation version, actor membership and rationale. Append-only audit records link actions to versions, actor and time. |
| Processing | Jobs reference their trigger and durable effect key. Outbox notifications reference committed changes and track delivery separately. |
| Retrieval | Versioned documents own ordered chunks with source spans and inherited access restrictions. |
| Investigation | Investigation runs reference incidents and input versions. Evidence links each claim to scoped revisions, trace spans, simulation rows or document chunks. |
| ML | Model experiments pin dataset, split, configuration and artifact identifiers. Predictions reference the experiment and versioned input. Keep weights outside Git. |

## Integrity and concurrency

- Give every row a primary key. For contest-owned records, expose a unique pair of contest and local ID for composite foreign keys. Use the same contest on both sides of links. Bind revision references to the correct attempt and candidates to members of the simulation's own snapshot. Enforce uniqueness of source events, revision numbers, snapshot attempts and candidate attempts within scope.
- Normalize shared facts and many-to-many links. Store flexible source metadata in validated, size-limited JSONB. Keep identities, permissions, verdict order and constraints relational. Select indexes from query plans and measured write costs for incident history, revision lookup and eligible jobs.
- Ingest an event, append any new revision, update the relevant input epoch and enqueue work in one transaction. Deduplicate exact retries. Quarantine incompatible duplicates. Freeze explicit membership under a consistent read of the epoch and rows. Never reconstruct past membership from current verdicts.
- For competing writes, acquire short-lived locks in a consistent order across paths. Start with contest scope, then relevant membership and incident, then simulation, with stable key order within a group. Coordinate permission and evidence changes through the same scope. Reserve pool capacity for interactive writes. Release connections before network calls or inference.
- Treat the epoch as an optimistic freshness check. Under lock compare the submitted snapshot, epoch, policy, evidence versions and candidate version against current state. Check role, completeness, decision eligibility and prior keyed receipt. Enforce one terminal decision per simulation version with a unique constraint. Reopening requires a new version.
- Commit the private transition, decision, audit entry, idempotency receipt and transactional outbox together. Roll back all changes on any error. On uncertain acknowledgement, reconcile by key before retrying. Dispatch only committed outbox entries through [duplicate-safe jobs](background-processing.md).

See [snapshot rules](../product/scoring-specification.md#freeze-the-inputs) and [ADR 013](../decisions/013-approval.md).
