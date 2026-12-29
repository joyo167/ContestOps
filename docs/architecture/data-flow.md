# REST contracts and investigation flow

These are design contracts for future interfaces. The server derives the actor from the authenticated session, checks membership and resource permissions on every request, and validates request and response shapes with Pydantic.

## Complaint ingestion

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as PostgreSQL
    participant W as Worker
    C->>A: Submit report with idempotency key
    A->>A: Authorize contest and validate report
    A->>D: Begin and check scoped request key
    alt First request
        A->>D: Save report, job and receipt in one transaction
        D-->>A: Commit confirmed
        A-->>C: Created with report ID
    else Same key and payload
        D-->>A: Return previous receipt and end transaction
        A-->>C: Existing report ID
    else Key reused with changed body
        A->>D: Roll back
        A-->>C: Conflict
    end
    W->>D: Claim committed work when available
```

Scope keys by contest, actor and operation. Bind a canonical payload fingerprint and resulting resource ID to a unique key. Concurrent first uses must serialize on this constraint. Recheck authorization before returning a prior receipt. Never repeat effects after a dropped response. Reject changed intent under the same key. Define retention against the retry window before release.

A receipt confirms persistence only. Expose pending, failed and completed processing separately. Let staff link complaints to incidents manually even if classification fails. Keep individual source reports accessible under their own permissions.

## Read and retry behavior

- Use REST reads for Incident Detail, evidence and job status. Return stable IDs, snapshot and epoch, server timestamp, source freshness and coverage. Paginate histories with stable cursors. Never imply a partial page is a complete score input.
- Start with one aggregate dashboard GET every three seconds per active client. Avoid overlapping requests, stagger starts, slow hidden tabs and discard stale responses. Consider server-sent events (SSE) only after measuring freshness and polling cost.
- Use created responses for committed resources and accepted responses for queued operations with status references. Return structured errors with a safe reason and correlation ID. Distinguish validation, missing authentication, denied access, stale state or key conflict, throttling and temporary outage.
- Retry transient reads and keyed writes only within a shared deadline. Respect retry hints and back off with jitter. After an uncertain commit, reconcile the original key. Refresh on stale state and require a new review for changed intent.

## Score simulation and human approval

```mermaid
sequenceDiagram
    participant H as Reviewer
    participant A as Application
    participant S as Scoring domain
    participant D as PostgreSQL
    H->>A: Request trial for scoped correction
    A->>D: Freeze snapshot and epoch
    A->>S: Supply frozen attempts and candidates
    alt Incomplete or invalid coverage
        S-->>A: Explain blockers
        A-->>H: Diagnostics only
    else Complete coverage
        S-->>A: Both boards and full differences
        A->>D: Save versioned private simulation
        A-->>H: Show impact and exact evidence
        H->>A: Submit keyed decision with rationale and epoch
        A->>D: Begin, lock scope and recheck authority and versions
        alt Stale or unsupported
            A->>D: Roll back
            A-->>H: Block approval and request review
        else Eligible new decision
            A->>D: Commit decision, audit and outbox together
            D-->>A: Confirm commit
            A-->>H: Private decision recorded
        end
    end
```

The application may delegate calculation to a worker. Keep long computations outside locks and label an intervening revision as stale. Require complete frozen coverage, an unambiguous basis and an authorized human. Replay an identical committed decision by key before applying a new transition. A competing decision must not overwrite the first. See [database invariants](database-design.md) and the [ambiguous case](../product/reference-scenario.md).
