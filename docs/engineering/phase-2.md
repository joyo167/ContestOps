# Local console v0.1

## Start and stop

Use Python 3.13, uv, Node (24 in CI, 25.8.0 locally), npm, Make and PostgreSQL 15 binaries on PATH. On a Mac with versioned Homebrew PostgreSQL, use `export PATH="$(brew --prefix postgresql@15)/bin:$PATH"` in the current shell if necessary. No system service or Docker is required.

```sh
make install
make dev
```

Visit http://127.0.0.1:5173/ and select Logic Sprint to follow the seven-attempt example. Choose Incident Center, Overlapping detector and Open simulator. Inspect clock 5, compare the statement, then run the complete correction. Try the incomplete version and see why no impact is available. Use Circuit Regional for a larger board and Winter Practice for empty views.

`make dev` starts the project database, applies pending migrations, imports the synthetic data and computes initial private trials. It runs FastAPI and Vite together in the foreground. In a second terminal use `make stop` to stop these servers and the private cluster. Ctrl+C in the foreground stops the two HTTP servers. Stop the database separately with `sh scripts/postgres.sh stop`. A restart uses `make dev` again. Keep this local demo on loopback. Every person with local access can view all synthetic records and compute trials.

| Command | Purpose |
| --- | --- |
| make db | Initialize or start a private PostgreSQL cluster and create missing development and test databases |
| make migrate / make status | Apply or inspect ordered SQL migrations |
| make seed | Import reviewed fixtures and run the canonical scorer on valid proposals |
| make test-db | Prepare the test database without clearing any database |
| make api / make web | Run individual loopback servers on ports 8173 and 5173 in separate terminals |
| make contracts | Regenerate TypeScript from the current FastAPI OpenAPI model |
| make test | Python lint, formatting, strict typing, tests and domain coverage |
| make web-test | ESLint, Vitest, TypeScript and Vite build |
| make browsers | Install official Playwright engines into the ignored project cache |
| make browser | Seed contestops_test and exercise separate test servers on ports 8174 and 5174 |

## Database setup and recovery

The [startup script](../../scripts/postgres.sh) uses the existing binaries to initialize only `.cache/postgres/data`, with a private socket in `.cache/postgres` and port number 55432. TCP is disabled. Local trust is confined to that owner-only directory. The cluster role is `contestops`. Do not grant other users access to the directory. The local setup needs no password. The [example environment](../../.env.example) documents the optional exported database name. There is no automatic dotenv loader. Normal development uses `contestops_dev`. Automated tests use `contestops_test`. CI uses a temporary service on loopback with run-scoped disposable configuration. No shared server on 5432 is involved.

```sh
psql -h "$PWD/.cache/postgres" -p 55432 -U contestops -d contestops_dev
.venv/bin/python -m database.migrate --test --status
```

[Migration discovery](../../database/migrate.py) requires contiguous NNN_name.sql files starting at 001. An advisory lock serializes the checksummed ledger and pending scripts in one transaction. A failure rolls back the batch. Read the filename and SQL error, correct unapplied SQL and retry. If an applied file changed, restore the original content from Git and append a new numbered migration for any correction. Never edit the ledger to suppress a mismatch. Stop and inspect a conflicting import before retrying. See the [interchange contract](../../integrations/rtl-judge/README.md).

For a connection failure check `.cache/postgres/server.log`, binary versions, socket path length and available ports. Check readiness at http://127.0.0.1:8173/api/v1/ready and run `make status`. A missing table requires migration. An empty contest catalog needs seeding. Use a short checkout path without single quotes. For a stale console PID run `make stop` and verify process identity before manual cleanup. A busy port is a reason to inspect its owner. Never stop an unrelated service or delete a cluster to free a port.

## Synthetic inputs

[The generator](../../database/seeds/demo.py) uses Python 3.13 and seed 10101. Regional attempts follow participant skill, problem difficulty, progression and retries. Every 47th attempt has a pending revision followed by settlement. The hypothetical C batch flips selected verdicts including two single-attempt teams to exercise entry and departure. It makes no claim about judge outcomes.

| Dataset | Participants | Problems | Attempts | Revisions | Cases / complaints |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logic Sprint | 3 | 2 | 7 | 7 | 3 / 5 |
| Circuit Regional | 160 | 6 | 1,198 | 1,223 | 3 / 5 |
| Winter Practice | 0 | 1 | 0 | 0 | 0 / 0 |
| Three valid boundary boards combined | 3 | 6 | 7 | 7 | 0 / 0 |

Each investigated contest has two epochs and six proposal versions. Epoch zero is an older freeze of the same evidence for stale checks. The first C statement omits overlap policy. The second requires overlap. Complaint links are manually supplied. The ambiguous incident and missing parity capture remain unresolved. Invalid Phase 1 boundary inputs remain rejection fixtures outside storage.

## Custom scenario checks

From [Logic Sprint](http://127.0.0.1:5173/synthetic-1/simulator?mode=custom) choose Problem C and Overlapping detector. Start each case from the original. These local results use solved problems / penalty minutes, in rank order. All four affected C attempts are included each time.

| Hypothetical edits | First | Second | Third |
| --- | --- | --- | --- |
| s4 to AC | Ada 2 / 30 | Ben 2 / 42 | Cam 1 / 15 |
| s5 to WA | Ada 2 / 70 | Ben 1 / 12 | Cam 1 / 15 |
| Both | Ada 2 / 30 | Ben 1 / 12 | Cam 1 / 15 |
| Reset and run | Ben 2 / 42 | Ada 2 / 70 | Cam 1 / 15 |

In Circuit Regional, changing r1197 to WA and r1198 to AC removes Team-159 and admits Team-160. Separately, reset and filter to original WA, select all 99 matches and set AC. The API covered 220 attempts, changed 63 scores, moved 138 retained participants, and reported eight entries and eight exits at the top-100 cutoff. Untouched source data and the two stored trials matched the pre-run database digest.

The [API regressions](../../tests/integration/test_scenarios.py) and [browser journeys](../../apps/web/tests/scenario.spec.ts) verify the four boards and scenario comparisons. Following the custom workspace change, `make test` passed 178 tests, including 60 integration cases. The domain retained full statement and branch coverage. Contract regeneration, frontend lint, four component tests, type checks and the production build passed. The expanded browser suite passed 81 tests. The earlier coverage and timing samples below predate the new route.

## Verification and limitations

Run `make test-db`, `make test`, `make contracts`, `make web-test`, `make browsers` and `make browser`. The locked Playwright runner uses Chromium, Firefox and WebKit sequentially. CI also installs system dependencies for all three. Tests create random schemas only after checking database and role and remove just those schemas. Browser tests reuse idempotent synthetic test data. Integration checks compare the [SQL oracle](../architecture/phase-2-schema.md) with Phase 1 for both investigated contests, empty and boundary boards, multiple revisions, bytewise ties and indirect movement. The review run passed 159 Pytest tests, two component tests and 66 Playwright cases. Domain coverage was 401/401 statements and 84/84 branches. A separate coverage run recorded API 451/456 statements and 26/28 branches, database Python 207/227 and 61/66, and the offline RTL fixture adapter 67/67 and 6/6. SQL itself is exercised by integration tests and excluded from Python coverage. See the [compatibility matrix](../../integrations/rtl-judge/compatibility.md).

Local Apple M2 with 8 GiB RAM, Python 3.13.7 and PostgreSQL 15.17. After one warm-up per route, five sequential loopback HTTP calls per route including body reads gave regional medians of 5.26 ms for overview, 16.00 ms for first-page standings, 8.82 ms for C evidence and 36.08 ms for a repeat private simulation. The last operation recomputes both boards and compares the persisted result. These measurements cover one client and warm data. The [capacity objectives](capacity-plan.md) remain unverified.

The demo bulk-loads small histories and paginates derived lists in memory. Its source catalog is fixed per contest. It has no real judge connection, identity enforcement, decisions, publication, worker recovery, inference or deployment. Phase 3 must establish authorization, reliable job processing, transactional review, retry behavior and recovery tests before private operational use. See the [API](../architecture/phase-2-api.md) and [interface notes](../design/console.md).
