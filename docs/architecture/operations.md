# Private operations in v0.2

The [local guide](../engineering/phase-3.md) covers setup and recovery. The application remains a Python monolith with separate API and worker processes. Both use PostgreSQL, the same synthetic registries and the Phase 1 scorer. No operational record is inserted into a public demo projection.

## Authentication and permissions

[Authentication](../../apps/api/auth.py) uses argon2-cffi's Argon2id defaults with per-password salts. Login checks a dummy hash for unknown names. The database limits requests by account and host to 10 and 60 per minute respectively, including successes. Responses to credential failures are generic. Credential reset revokes existing sessions. Users can sign out of one or all sessions. There is no registration, email recovery or external identity service.

Each successful login revokes the presented session and issues fresh 32-byte random opaque session and CSRF values. Only SHA-256 digests are persisted. Both cookies are host-only, HttpOnly, SameSite Strict, scoped to `/api/ops` and expire after eight hours. Server expiry and revocation apply independently of browser storage. The UI obtains the anti-forgery value from the current-user response for in-memory use. It never receives the session secret as JSON. Mutations require a trusted Origin and X-CSRF. Login uses a fixed custom header to require a browser preflight. Subsequent writes compare the supplied token with the digest bound to the authenticated session.

Only the two loopback UI origins are configured for credentialed CORS. The local HTTP exception is for 127.0.0.1 and the test client. HTTPS sets Secure. Before any nonlocal use require TLS, a dedicated trusted origin, host and proxy validation, secure-only cookies, externalized secrets, database privilege separation, retention limits and load testing. Cookies are shared across ports on a host. Run only trusted local services. The application role owns the local schema.

The [permissions matrix](../product/requirements.md#permissions-matrix) is enforced through account state, membership, one effective role per contest, problem assignments and resource references. All roles are database-derived. No AI account or authority exists. [Private reads](../../apps/api/workspace.py) use a consistent database snapshot. Participants see only their own submissions, reports, receipt notifications and reviewed updates. Setters require both a current problem assignment and explicit case assignment for evidence, history and case notifications. Reviewers inspect case files and audit history without write rights. Directors manage reports, cases, updates, review and queue recovery.

The [private UI](../../apps/web/src/operations.tsx) polls the session and selected workspace at three-second intervals, pauses interval refresh when hidden and cancels unused queries. Session identity, expiry, role, assignments and contest separate cached views. Logout clears user queries and scenarios and broadcasts a session change to other tabs. Permission changes take effect on the next server request. While disconnected a previous view can be marked stale. Do not use shared browsers for sensitive data.

## REST resources

Phase 4 extends the same session and command boundary with [replay and alert endpoints](monitor.md#postgresql-and-api).

Use the generated [OpenAPI types](../../apps/web/src/api.d.ts) and the local interactive schema at http://127.0.0.1:8173/docs. Paths here start at `/api/ops`.

| Method | Path | Contract |
| --- | --- | --- |
| POST | /login | Login and password, trusted Origin and X-CSRF set to login |
| GET | /me | Current login, expiry, authorized contests and anti-forgery value |
| POST | /logout, /sessions/revoke | Revoke this session or all sessions |
| GET | /{contest}/workspace | Scoped projection including authorized inbox and status |
| GET | /{contest}/receipts/{receipt} | Owner-only durable receipt |
| POST | /{contest}/commands | Strict discriminated request, X-CSRF and Idempotency-Key |
| GET | /{contest}/jobs/{job} | Authorized job status, timing and sanitized reason |

[Command contracts](../../apps/api/commands.py) cover complaint, create, link, unlink, assign, attach, severity, transition, note, investigate, propose, simulate, submit, approve, reject, request_evidence, update, import and retry. A committed synchronous operation returns 201. A scheduled operation returns 202 with a stable resource ID, job ID and status URL. Status maps Ready to Queued, Leased to Running and Retry waiting to Retry scheduled. Completed, Failed, Quarantined and Superseded are explicit outcomes. Participants receive a durable receipt without staff job details.

Authentication failures use 401, denied scope 403, unavailable objects 404, changed inputs 409, invalid requests 422, login throttling 429 and storage failures 503. No raw exceptions, token digests or lease secrets are exposed in responses. Method, route template, correlation ID, duration and status support diagnosis. Avoid recording request bodies, credentials and operational browser traces.

## Schema and write boundary

[003](../../database/migrations/003_operations.sql) adds operational tables. [004](../../database/migrations/004_review_integrity.sql) protects scored versions, checks activation at commit and scopes delivery. Both extend the checksummed ledger after the [Phase 2 schema](phase-2-schema.md).

| Records | Relationship |
| --- | --- |
| accounts, sessions, login_limits | Password verification, session digests and bounded attempts |
| memberships, assignments | Contest authority, participant identity and problem scope |
| receipts, groupings, cases | A private complaint doubles as its durable receipt. Multiple links preserve each complaint separately. |
| evidence_versions, corrections | A versioned investigation job pins source, rule, membership and report. An immutable proposal carries every candidate and its human rationale. |
| reviews, decisions, active_reviews | One simulation per proposal, one terminal decision per simulation, one private active reference per problem and contest |
| requests, audit | Durable request outcomes, incident history, notes and transition details |
| workers, jobs, job_attempts | Worker liveness, investigation requests, leases and each attempt |
| outbox, inbox, bulletins | Stable notification intents, deduplicated local delivery and approved updates |

A contest advisory lock serializes mutations with imports. The API rechecks the session, locks membership and assignment rows, then locks the incident before the simulation and active reference. A unique key covers contest, authenticated actor, operation and request key. Canonical sorted JSON of the validated body binds intent. The same key and payload recover the committed receipt after a lost response. Changed intent conflicts. Authorization runs before replay. Failed transactions retain no success receipt. Keys and business history have no automatic expiry in v0.2. The UI reuses a pending key on retry while mounted. Preserve the original key for programmatic reconciliation across restarts. Define retention and purging before accepting real data.

Complaint, request identity, audit and follow-up job commit together. Complaint text stays in the receipt. Linking validates contest and problem. Linking, unlinking, reassignment, source replacement and manual lifecycle changes advance the investigation version. Internal notes and severity changes have independent audit entries. An older file remains inspectable but cannot authorize a new calculation.

## Incident lifecycle

| From | Allowed destinations |
| --- | --- |
| Open | Investigating, Awaiting evidence, Dismissed |
| Investigating | Awaiting evidence, Resolved, Dismissed, Ready for review through setter submission only |
| Awaiting evidence | Investigating, Dismissed |
| Ready for review | Awaiting evidence, Resolved, Dismissed |
| Resolved or Dismissed | Reopened with rationale |
| Reopened | Investigating, Awaiting evidence, Dismissed |

A director request for further evidence returns the case to Awaiting evidence and records the reason. Neither completion nor a decision closes a case. A director changes the case lifecycle separately.

## Simulation and decision

The worker prepares the trace and applicable statement. The setter supplies the entire reviewed synthetic fixture with revision and event bindings. The server independently checks affected membership, multiplicity, exact source outcomes, snapshot and statement. Missing traces, ambiguity, stale evidence and incomplete batches block review. Custom [hypothetical overrides](phase-2-api.md#custom-hypothetical-input) have no route to a review or an active reference.

Scoring and impact preparation move a private review from Queued through Scored to Calculated. Only the assigned author can submit it as Pending. The director supplies the exact proposal, simulation, case version, expected active reference and rationale. The transaction validates the current epoch through the latest snapshot, checks evidence and author permissions again and verifies the computed result identity. A stale attempt records no terminal decision.

Under [ADR 013](../decisions/013-approval.md), a terminal transition, conditional private activation, decision, audit event, idempotency receipt and outbox intent with delivery job commit together. Rejection leaves the previous active reference intact. Further evidence is a nonterminal request on the case, requiring a fresh file and proposal. A unique decision key and immutable projections prevent competing terminal outcomes. Audit sequence, actor, correlation ID, before and after states, source versions and rationale reconstruct actions. The worker records the initiating user with the job ID as correlation. Ordinary SQL updates and deletes on audit rows are blocked. An owner can disable triggers or truncate tables. This is an application integrity guard without external tamper evidence.

## Work and delivery

[Claims](../../apps/worker/queue.py) use short transactions and FOR UPDATE SKIP LOCKED. Due time gates execution. Every 30 seconds of age adds a priority point to prevent starvation. The default process runs one execution lane. Each attempt receives a new random owner token. Lease expiry, heartbeats and the final ownership predicate use database time. Calculations and import normalization run outside write transactions. The [worker](../../apps/worker/main.py) checks case version, current snapshot, assignment and ownership before writing effects. A second expiry check on completion rolls back even a result written just before ownership loss.

A lost worker may finish CPU work but cannot publish stale output. Expired leases and transient errors use exponential delays capped at 120 seconds before 20% jitter. Exhaustion including the last expired lease yields Failed. Invalid input is quarantined. Changed scope yields Superseded. The worker recovers outstanding rows after restart, backs off up to two seconds when idle and drains current work on termination. Outbox and inbox use a unique contest/event identity. Insertion and delivery completion share the transaction, so repeats cannot duplicate a local message. No external delivery is attempted. An unsuccessful notification cannot undo a committed decision.

System Health reports live API/database reachability, process heartbeats within 60 seconds, per-contest state counts, oldest waiting time, attempt duration, delivery backlog and sanitized failures. A director may grant one more attempt to an exhausted Failed job. The retry is audited. Quarantined or superseded inputs require investigation and a new valid request.

## Complaint routing API

[Routing resources](../../apps/api/routing.py) under /api/ops/{contest} require a current director session for the same contest. Participant receipts retain their original projection. Requests that write or preview require the existing origin and CSRF checks. The sandbox never creates an idempotency record, changes a case or stores complaint text.

| Endpoint | Behavior |
| --- | --- |
| GET /routing | Versioned director and worker history by receipt, review counts, last-job backlog and failures, topic and problem counts and UTC arrival buckets |
| GET /routing/model | Available version, dataset, threshold, labels and saved offline metrics. No raw corpus or model weights. |
| POST /routing/try | Up to 3,000 characters of synthetic text and optional comparison model name. Returns one advisory prediction, insufficient input or unavailable. |
| POST /commands | Supply receipt, revision and an idempotency key. Use accept_route for a current eligible suggestion, assign_route with a category for manual assignment, correct_route with a different category, defer_route for manual review or reclassify for a new durable job. |

The original complaint job runs classification outside the write transaction. The worker rechecks the input fingerprint under lock. A missing model produces an unavailable record while leaving notification and manual handling usable. The service pins human edits to the latest routing revision. A stale revision returns 409. Audit inspection follows the existing staff policy. A director's manual assignment remains available even with no model history. See [storage](database-design.md#advisory-routing-history) and [operating procedure](../engineering/phase-5.md).
