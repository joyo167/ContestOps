# Implemented PostgreSQL schema

[Migration 001](../../database/migrations/001_evidence.sql) defines the local v0.1 model. [Migration 002](../../database/migrations/002_bind_evidence.sql) checks candidate problem scope and blocks additional candidate lines after a result is persisted. A generated snapshot key and proposal identity check bind result JSON to its relational proposal. Incident counts use the selected snapshot membership, including when a later import has already arrived. Every child key includes the contest. The schema migration ledger is independent. The [Phase 0 model](database-design.md) also describes future role, review and worker tables.

```mermaid
erDiagram
    contests ||--o{ participants : registers
    contests ||--o{ problems : lists
    problems ||--o{ statements : versions
    contests ||--o{ imports : receives
    imports ||--o{ attempts : introduces
    imports ||--o{ revisions : delivers
    participants ||--o{ attempts : submits
    problems ||--o{ attempts : scopes
    attempts ||--o{ revisions : retains
    imports ||--o| snapshots : freezes
    snapshots ||--o{ members : includes
    revisions ||--o{ members : pins
    statements ||--o{ incidents : explains
    participants ||--o{ complaints : files
    problems ||--o{ complaints : concerns
    incidents ||--o{ links : groups
    complaints ||--o{ links : relates
    incidents ||--o| traces : captures
    incidents ||--o{ proposals : motivates
    snapshots ||--o{ proposals : anchors
    proposals ||--o{ candidates : supplies
    members ||--o{ candidates : identifies
    proposals ||--o| runs : produces
```

The start and observation times use UTC sessions and microsecond timestamps. Integer elapsed microseconds preserve comparisons across exact ties. Each epoch stores source, envelope digest and capture time. Snapshot identity includes the full normalized Phase 1 history. Membership joins to one exact revision per attempt. Reconstruction reads only history up to that revision and checks the fingerprint. Evidence triggers reject updates and deletes. Database owners can still alter objects. This is a local integrity guard, without a tamper-proof audit service.

Candidates are raw input lines keyed by proposal and ordinal. This deliberately preserves duplicates for diagnostics. Composite foreign keys bind every candidate to a member of that proposal's snapshot. Before scoring, the API checks ambiguity, trace presence, scope, missing and repeated IDs. The engine independently enforces coverage and revision binding. A valid private run stores one immutable JSONB projection of both boards, pair evidence and changes per proposal version, alongside the engine identifier. The normalized originals and candidate rows remain the replay inputs. An import never modifies a prior run. A trial request on a superseded snapshot fails.

[Custom scenarios](phase-2-api.md#custom-hypothetical-input) read the pinned evidence and use transient candidates in memory. Their identities never enter proposals or runs. The final freshness read detects a superseding import during scoring. Results identify the precise snapshot even if another import follows immediately. No migration is required.

## Reads and transactions

Psycopg uses a pool of zero to four connections with bounded waiters, three-second acquisition timeout and a five-second statement timeout. The CLI uses short-lived connections. Reads use parameterized bulk queries against pinned IDs. Immutable source rows and fixed registries permit connection release between reads. Scoring takes place outside database transactions. Import and result insertion take the same transaction advisory lock on contest identity. Result insertion rechecks the latest snapshot and compares any stored result on replay. No HTTP call runs inside that transaction.

## Query plan observations

Local PostgreSQL 15.17 with 1,198 regional attempts, 1,223 revisions and two snapshots. One EXPLAIN and one EXPLAIN ANALYZE with buffers per query, following seed and application reads.

| Query | Observed strategy | Execution time |
| --- | --- | ---: |
| Single revision history for r0047 | Bitmap index scan on revisions primary key | 0.020 ms |
| All C attempts in time order | Bitmap index scan on attempt_problem | 0.081 ms |
| Full selected membership | Sequential scans across membership, attempts and revisions | 1.070 ms |
| Independent trial ranking | Candidate primary key bitmap scan, full evidence scans and window ranking | 2.712 ms |

The problem index narrows a scoped investigation. The participant index supports per-player lookup. Reading most of a small contest favors scans. These are single local observations. Re-evaluate at larger volumes. [Reconciliation SQL](../../database/queries/reconcile.sql) uses a windowed first acceptance and conditional aggregation with a strict time comparison, then ranks by solves, penalty and C collation in a UTF-8 database. Supply a validated proposal or NULL, contest and snapshot in that order. The query assumes valid coverage. Only the Python scorer supplies application standings.
