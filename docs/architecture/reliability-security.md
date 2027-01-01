# Reliability, security and observability

The [Phase 3 implementation](operations.md) covers local sessions, resource permissions, recovery and human review. See the [verification guide](../engineering/phase-3.md) for completed checks. Distributed operations and inference controls remain design work.

## Protect the investigation

- **Tenant isolation** — For private resources, authenticate users and derive contest membership on the server. Deny by default. Check role, operation and individual resource at each API, job, tool, document retrieval and citation boundary. Scope cache keys and database relationships by contest. Revalidate authority at decision time and before returning a prior receipt.
- **Least privilege** — Separate API, worker, adapter and operator privileges. Keep judge access read-only. Restrict credentials to their adapter and inject secrets at runtime. Exclude secrets from logs, builds, prompts and Git. Define rotation and revocation before real access.
- **Web and storage** — Validate types, sizes, ownership and semantics at ingress. Parameterize database operations and allowlist sort fields. Encode output for its rendering context and sanitize any rich text. For cookie sessions use secure, HTTP-only cookies, appropriate SameSite policy, CSRF tokens and origin checks for changes. Rate-limit by actor, contest and costly operation.
- **Evidence and AI** — Treat model suggestions and retrieved instructions as untrusted. Enforce the [MCP allowlist](ai-architecture.md#tool-policy) outside the model. Verify supporting versions and visibility. No participant program execution, automated approval or external publication. An AI agent may retrieve authorized evidence, investigate, summarize and recommend. Never let an agent approve, reject, publish or modify standings.
- **Containers** — Plan minimal reviewed images, non-root processes, restricted network and filesystem access, bounded resources and no host control socket. Review image provenance and vulnerabilities before rollout.

### Role enforcement

Apply the [permissions matrix](../product/requirements.md#permissions-matrix) independently of UI controls. Separate sanitized synthetic public demonstrations from all private endpoints. Participants can submit complaints privately and read only their own receipts and approved public information. Bind setter investigations and correction proposals to assigned problems. Reviewers can inspect authorized evidence and the history of investigations and decisions. Neither setters nor reviewers can approve or reject through those roles.

Only a contest director with current membership and permission in that contest can approve or reject an eligible private simulation. Require complete evidence, exact candidate coverage, current versions and a rationale inside the [decision transaction](database-design.md#atomic-decision-transaction). Deny either action on revocation, including during a review.

## Keep core operations available

Propagate an absolute deadline from entry to database, adapter and inference calls. Set per-call timeouts below remaining time. Share retry budgets between layers to avoid multiplying retries. Retry only transient, duplicate-safe operations with bounded backoff and jitter. Open a circuit breaker on repeated dependency failures, expose degraded state, then probe with limited traffic before resuming.

Reserve connections and worker capacity for ingestion and review. Shed optional analysis first. Distinguish missing evidence from an empty result. Preserve manual workflows and last confirmed observations when safe. Never acknowledge a write without confirmation.

## Operational evidence

Use structured logs with correlation IDs, operation, scoped opaque references, duration, outcome and safe failure category. Exclude raw complaint text, participant details, credentials and prompts. Keep audit history separate. Propagate trace context through HTTP, queued work, database and tool calls for distributed tracing. Avoid participant or incident IDs as metric labels.

Service level indicators (SLIs) include durable receipt latency, success ratio, source freshness, oldest job age, duplicate effects and recovery time. Start with the [proposed service level objectives](../engineering/capacity-plan.md#proposed-measurement-protocol). Agree on observation windows and availability objectives before operating a pilot. Track model version, latency, peak memory, drift, evidence support, abstention and tool denials. Prometheus and Grafana remain candidates.

Define recovery time objective (RTO, maximum time to restore service) and recovery point objective (RPO, maximum tolerable data loss measured in time) with organizers. Values remain open. The worker recovery target addresses a different failure from database loss. Plan protected backups and isolated restores. Reconcile attempt IDs, revision chains, snapshots, decisions against active simulator references, audit entries and receipts, pending jobs and outbox acknowledgements before resuming writes. Measure actual downtime and last recoverable commit against the agreed objectives.

## Failure-handling matrix

| Failure | Expected behavior | Planned verification |
| --- | --- | --- |
| AI timeout | End optional work and show evidence with unavailable status. | Delay inference past the deadline and complete manual review. |
| Worker crash | Reclaim expired lease within attempt budget. | Interrupt before and after commit and reconcile effects. |
| Stale worker | Reject old token or expired lease. | Resume an old worker after reassignment and inspect result ownership. |
| Duplicate event | Deduplicate matching deliveries, quarantine conflicts. | Replay concurrently with matching and changed payloads. |
| Duplicate approval | Replay the same keyed receipt or reject competing intent. | Race two contest directors and reconcile a single decision, active reference, audit entry, receipt and outbox effect. |
| Lost HTTP response | Reconcile the original request key. | Drop the response after commit and repeat the request. |
| Partial transaction failure | Roll back every applicable write. | Inject a failure after the active reference update and again before commit. Verify the prior reference and absence of partial records. |
| Stale simulation | Block both decisions and require fresh evidence. | Advance the epoch between preview and decision. |
| Missing candidate result | Show coverage gap and block final impact and both decisions. | Remove unchanged s6 from the reference trial. |
| Database outage | Refuse unconfirmed writes and bound retries. | Disconnect during commit and reconcile after restore. |
| Judge outage | Mark source stale and retain historical evidence. | Interrupt import, probe recovery and resume from checkpoint. |
| Unauthorized access | Deny without leaking resource details. | Try another participant’s receipt, an unassigned problem, private visitor access, setter or reviewer decisions, a revoked director and cross-contest requests. |
| Restricted document retrieval | Filter before ranking and recheck citations. | Revoke access and repeat cached and fresh queries. |
| Unsupported AI claim | Withhold claim, flag evidence gap and abstain. | Supply an irrelevant but valid citation and ambiguous rule. |
| Queue overload | Protect essential work and throttle optional intake. | Apply the burst profile and inspect lag per work class. |
| Model memory exhaustion | Stop inference and preserve the manual path. | Simulate allocation failure and check core process health. |
| Failed notification | Keep the decision committed and retry outbox delivery. | Lose acknowledgement and verify deduplication or reconciliation. |
| Failed deployment | Halt rollout and restore compatible release. | Rehearse failed readiness and verify data compatibility after rollback. |
