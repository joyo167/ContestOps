# Durable background processing

The [local worker](operations.md#work-and-delivery) implements this queue with PostgreSQL. Its [recovery tests](../../tests/integration/test_recovery.py) include takeover and last-attempt expiry. Persist the trigger and its job atomically. Workers may execute work more than once. The durable result must be unique for the logical operation and input version.

```mermaid
stateDiagram-v2
    [*] --> Ready
    Ready --> Leased: Claim due job
    Leased --> Leased: Renew valid lease
    Leased --> Complete: Commit owned result
    Leased --> Retry: Transient failure or expiry
    Retry --> Ready: Backoff elapsed and budget remains
    Retry --> Failed: Budget exhausted
    Leased --> Quarantined: Invalid input
    Complete --> [*]
    Failed --> [*]
    Quarantined --> [*]
```

## Claim, execute and commit

1. Select due work in a short transaction. Evaluate `FOR UPDATE SKIP LOCKED` under contention. Order by priority and age, bound batch size and reserve capacity for essential imports and review-related work. Monitor oldest waiting time per class and age delayed work to prevent starvation.
2. Increment the execution count, assign a fresh ownership token and set an expiry using database time. Commit the claim before processing. Start evaluation with a **60-second lease**, **20-second heartbeat** and **four total attempts** including the first. Tune against measured pauses, job length and recovery needs.
3. Execute outside the transaction. Renew only a matching, unexpired lease in a separate short transaction. Stop work on ownership loss. Never hold row locks during inference or remote I/O.
4. Before publishing, atomically recheck leased state, token, unexpired lease and input version. A stale worker must discard output even if nobody has reclaimed the lease. A superseded input requires fresh work. Commit the uniquely keyed effect, any follow-up jobs or outbox rows and completion together.
5. On expiry or transient failure, schedule bounded exponential backoff with jitter within the deadline. Reclaim only expired leases and issue a new token on each claim. Quarantine invalid payloads immediately. Retain exhausted jobs with sanitized reasons for inspection and controlled replay.

## Delivery and verification

An outbox dispatcher reads committed notifications, sends a stable delivery key and records acknowledgement. A crash after sending can repeat delivery. Require receiver deduplication where available and reconcile ambiguous sends. Notification failure never undoes a decision. Avoid promises of exactly-once external delivery.

Plan interruption checks before and after commit, concurrent claims, token replacement, late heartbeats, repeated delivery and a flood of optional inference work. Compare durable effects to source IDs, queue age and [recovery targets](../engineering/capacity-plan.md). Consider a broker only under [ADR 005](../decisions/005-background-processing.md).
