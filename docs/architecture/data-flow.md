# REST contracts and investigation flow

See the [implemented private REST resources](operations.md#rest-resources) for the local subset of these design contracts. For private requests, derive the actor from the authenticated session and enforce the [permissions matrix](../product/requirements.md#permissions-matrix) on every operation and resource. Validate request and response shapes with Pydantic. Public visitors may read only a separate sanitized synthetic demonstration.

## Complaint ingestion

```mermaid
sequenceDiagram
    participant C as Participant
    participant A as API
    participant D as PostgreSQL
    participant W as Worker
    C->>A: Submit private complaint with idempotency key
    A->>A: Verify participant scope and validate report
    A->>D: Begin and check scoped request key
    alt First request
        A->>D: Save report, job and receipt in one transaction
        D-->>A: Commit confirmed
        A-->>C: Own complaint receipt
    else Same key and payload
        D-->>A: Return previous receipt and end transaction
        A-->>C: Same participant receipt
    else Key reused with changed body
        A->>D: Roll back
        A-->>C: Conflict
    end
    W->>D: Claim committed work when available
```

Scope keys by contest, actor and operation. Bind a canonical payload fingerprint and resulting resource ID to a unique key. Concurrent first uses must serialize on this constraint. Recheck authorization before returning a prior receipt. Never repeat effects after a dropped response. Reject changed intent under the same key. Define retention against the retry window before release.

A participant can read only their own complaint receipts and approved public information. Match both contest and owner on receipt reads and retries. A receipt confirms persistence without revealing private reports, incidents or worker status. Expose processing state and manual complaint linking only under separate resource permissions, even if classification fails.

## Read and retry behavior

- Use REST reads for Incident Detail, evidence and job status. Return stable IDs, snapshot and epoch, server timestamp, source freshness and coverage. Paginate histories with stable cursors. Never imply a partial page is a complete score input.
- Start with one aggregate dashboard GET every three seconds per active client. Avoid overlapping requests, stagger starts, slow hidden tabs and discard stale responses. Consider server-sent events (SSE) only after measuring freshness and polling cost.
- Use created responses for committed resources and accepted responses for queued operations with status references. Return structured errors with a safe reason and correlation ID. Distinguish validation, missing authentication, denied access, stale state or key conflict, throttling and temporary outage.
- Retry transient reads and keyed writes only within a shared deadline. Respect retry hints and back off with jitter. After an uncertain commit, reconcile the original key. Refresh on stale state and require a new review for changed intent.

## Score simulation and human approval

```mermaid
sequenceDiagram
    participant P as Problem setter
    participant A as Application
    participant D as PostgreSQL
    participant R as Reviewer
    participant C as Contest director
    P->>A: Propose correction for assigned problem
    A->>A: Verify assignment and evidence access
    A->>D: Freeze snapshot and epoch
    A->>A: Check coverage and calculate only if complete
    alt Incomplete or invalid inputs
        A-->>P: Diagnostics only
    else Complete trial
        A->>D: Save private version and full board differences
        R->>A: Request investigation and decision history
        A-->>R: Authorized read-only evidence and history
        C->>A: Request private trial for review
        A-->>C: Show authorized evidence and trial version
        C->>A: Approve or reject with key, rationale and epoch
        A->>D: Begin and lock scope in order
        A->>D: Check current director membership and permission
        alt Unauthorized
            A->>D: Roll back without decision
            A-->>C: Deny access
        else Authorized replay of identical committed request
            D-->>A: End transaction with prior receipt
            A-->>C: Original receipt
        else New decision request
            A->>D: Recheck versions, evidence and candidate coverage
            alt Ineligible, stale, conflicting or missing rationale
                A->>D: Roll back without decision
                A-->>C: Report blocker
            else Eligible and reason supplied
                A->>D: Transition simulation and update active reference if approved
                A->>D: Save decision, audit entry, receipt and outbox entry
                D-->>A: Confirm single commit
                A-->>C: Private decision recorded
            end
        end
    end
```

The application may delegate calculation to a worker. Keep long computations outside locks and label an intervening revision as stale. Require complete evidence, an unambiguous basis, exact candidate coverage and current versions for either decision. Return a conflict for a reused key with changed intent. A competing decision must never overwrite the first.

Only contest directors may submit decisions. A setter's proposal, a reviewer's inspection or an agent's recommendation cannot authorize a transition. A rejection leaves the active private simulator reference unchanged. See the [atomic decision transaction](database-design.md#atomic-decision-transaction) and [ambiguous case](../product/reference-scenario.md).
