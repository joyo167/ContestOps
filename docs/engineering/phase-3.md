# Phase 3 local runbook

## Setup

Use the [Phase 2 prerequisites](phase-2.md#start-and-stop). Run from the repository root with Python 3.13, uv, PostgreSQL 15 binaries, Make, Node and npm. Keep the project on loopback. Personal spending remains ₹0.

```sh
make install
make dev
```

The [launcher](../../scripts/console.py) starts the isolated cluster, runs migrations and idempotent synthetic seeds, provisions missing local accounts and supervises FastAPI, Vite and a worker. Use http://127.0.0.1:5173/operations for private synthetic operations. The separate public demo remains at http://127.0.0.1:5173/regional/overview. Check http://127.0.0.1:8173/api/v1/ready and http://127.0.0.1:8173/docs.

Open `.cache/contestops_dev-accounts.json` privately in a local editor. This owner-only ignored file maps synthetic accounts to random passwords. Never paste it into issues, messages, screenshots or logs. Use separate browser profiles or isolated contexts for different people. Normal tabs share a login. Sign out from the account menu before switching. Use **End all sessions** to revoke other browsers. `make reset-accounts` rotates demo passwords, replaces the local file and revokes sessions. The separate browser-test database uses its own disposable credentials.

| Task | Command |
| --- | --- |
| Start the private database or inspect migrations | `make db`, `make status` |
| Prepare schema, fixtures and accounts in order | `make migrate`, `make seed`, `make accounts` |
| Run processes separately | `make api`, `make web`, `make worker` |
| Stop the supervised processes and isolated database | `make stop` |
| Restart after shutdown | `make dev` |

The worker accepts CONTESTOPS_WORKERS (1–4, default 1), CONTESTOPS_LEASE (seconds, 60), CONTESTOPS_HEARTBEAT (seconds, 20), CONTESTOPS_ATTEMPTS (4) and CONTESTOPS_BACKOFF (base seconds, 2). Keep heartbeat below lease. The local PostgreSQL socket is under `.cache/postgres` on port number 55432. Do not stop or reset shared servers.

## Reproduce the investigation

1. In Logic Sprint, sign in as the first participant. Submit a private report for Problem C, s4. Include clock five in the description. Verify the durable receipt. Repeat with the second participant and s5. Neither account should see the other's receipt.
2. As a director, open Complaint Center to inspect both reports. Create a high-severity Problem C incident in Incident Center. Expand Complaint links and link each report. Assign the Problem C setter. Attach Overlapping detector v2 and move the incident to Investigating.
3. As the assigned setter, open the case. Prepare investigation and wait for the worker. Check the mismatched pulse, the rule and four frozen revisions. Explain why the fixture applies and propose the complete synthetic batch. Request simulation. Once the impact report is ready, submit for review.
4. In the director's Review Center, inspect the Pending item. Check the candidate changes to s4 and s5 and the unchanged s6 and s7. Ada becomes first with 2 solves and 30 minutes, Ben second with 1 and 12, Cam third with 1 and 15. Compare the full boards before deciding.
5. Choose Approve private simulation, write a meaningful rationale, review and confirm. Verify the setter inbox, decision timeline, active private reference and Audit History. The original board still leads with Ben. Use a separate director transition to resolve the case.
6. Sign in with the reviewer role to inspect history. No write controls should be available. Use System Health as director to inspect job attempts, the outbox and the synthetic import replay. This replay uses the fixed source envelope and the idempotent importer. It does not accept uploads.

Try a new case for rejection, or request more evidence and investigate again with a fresh version. Select the version 1 overlap source for a blocked rule. The parity source lacks a trace. Missing candidates, wrong outcomes, revoked permissions, stale snapshots, lost responses, worker interruption and transaction rollback are exercised by the isolated tests below. Never edit the development database to manufacture a failure.

## Recovery and verification

On an uncertain write, retry the same inputs in the mounted form. API clients must retain the original idempotency key. After a reload, inspect existing receipts, audit events and job history before making another request. On a stale conflict, refresh the case and re-evaluate evidence and active state. Failed jobs stay inspectable. Restart the worker after an interruption and allow the lease and backoff to elapse. Check System Health before manually retrying an exhausted transient job. Resolve bad evidence at its source. Never clear the migration ledger, rewrite a stored run or delete a lease to make progress.

```sh
make test-db
make test
make contracts
git diff --exit-code -- apps/web/src/api.d.ts
make web-test
make browsers
make browser
```

The browser command refreshes only synthetic test credentials. It starts its own worker, API and frontend against contestops_test on ports 8174 and 5174. One Playwright worker runs the three engines sequentially. Private tests disable tracing to avoid capturing credentials. Local ignored screenshots live under `artifacts/operations/`.

- [Upgrade](../../tests/integration/test_upgrade.py) rebuilds an isolated populated Phase 2 copy and compares the source fingerprint and stored results after migration.
- [API and decisions](../../tests/integration/test_ops.py) use separate sessions, barriers, PostgreSQL locks and an injected transaction failure. Check one receipt and follow-up per retry, one terminal outcome per simulation, no stale activation and no evidence mutation.
- [Worker and session tests](../../tests/integration/test_recovery.py) force expiry using database timestamps, race independent connections, fail between delivery and job completion and verify a single local effect after replay.
- [Multi-user journeys](../../apps/web/tests/operations.spec.ts) exercise two participants, a setter and a director in separate contexts, plus reviewer isolation, failure recovery and logout.

The local run passed 198 Python tests, including all 178 prior cases. Phase 1 domain coverage remained 401/401 statements and 84/84 branches. Separate in-process coverage measured API 1039/1047 statements and 115/118 branches, worker 158/203 and 48/68, database Python 211/231 and 61/66. These numbers exclude SQL and coverage from live browser processes. Six component tests passed. The verified browser matrix comprises 29 cases per engine, including the prior 42 axe scans and 12 additional Chromium scans of six operational screens in both themes.

## Limits

This is a local synthetic milestone. Large histories and evidence are read into memory. Load and fairness under sustained production demand remain unmeasured. Review candidates come exclusively from the complete reviewed synthetic source. Automated accessibility does not establish WCAG compliance, native Safari behavior or screen-reader usability. The [architecture](../architecture/operations.md) describes retention, cookie and owner-privilege limits. No official scoring changes, external notifications, machine learning or live judge ingestion are enabled.
