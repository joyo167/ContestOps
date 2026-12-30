# Console REST API

Run the [local stack](../engineering/phase-2.md) and visit http://127.0.0.1:8173/docs or http://127.0.0.1:8173/openapi.json. All paths below start with `/api/v1`. Substitute `/contests/{contest}` for C and `/contests/{contest}/incidents/{incident}` for I.

| Method | Resource | Response |
| --- | --- | --- |
| GET | /health, /ready | Process liveness, database schema availability |
| GET | /contests, C | Catalog and selected contest metadata |
| GET | C/overview, C/snapshot | Aggregate counts, 12 equal activity buckets and frozen provenance |
| GET | C/problems, C/problems/{problem}/statements | Problem statistics and ordered statement versions |
| GET | C/submissions, C/submissions/{attempt}/revisions | Selected attempts by elapsed time and immutable history by revision |
| GET | C/incidents, I | Updated first, with scope counts and statement |
| GET | C/complaints, I/complaints | Report counts, distinct reporters, texts and manual associations |
| GET | I/evidence, I/trace | Pinned attempts and proposal coverage, or clock comparison |
| POST | I/simulations | Validate a private proposal and compute or verify a persisted result |
| GET | C/simulations/{proposal}, C/simulations/{proposal}/impact | Before and after rows, or impact only |
| GET | C/standings, C/standings/{participant} | Ranked rows with charged attempts and first AC evidence |

Submissions, incidents, complaints and standings accept zero-based offset and limit from 1 to 100 (default 25). Use problem for all except standings, participant for submissions, q for text or participant search on the other three, and severity and status for incidents. Standings accept a saved proposal ID for trial rows. Filtering and slicing preserve ranks calculated over the complete board.

```sh
base=http://127.0.0.1:8173/api/v1/contests/synthetic-1
curl -fsS "$base/incidents/inc-001/trace"
curl -fsS "$base/standings?q=Ada"
snapshot=$(curl -fsS "$base/snapshot" | .venv/bin/python -c 'import sys,json; print(json.load(sys.stdin)["snapshot"])')
curl -fsS -H 'Content-Type: application/json' -d "{\"proposal\":\"correction-1\",\"snapshot\":\"$snapshot\"}" "$base/incidents/inc-001/simulations"
curl -fsS "$base/standings?proposal=correction-1"
```

Simulation accepts only the current snapshot, a proposal belonging to that incident and optional mode `private`. One immutable run per contest and proposal makes repeats safe. The server loads candidates itself. A missing resource returns 404, stale inputs or missing trace 409, invalid requests, blocked coverage and ambiguous interpretations 422, and database unavailability 503. Error bodies contain code, message and request_id. Match X-Request-ID to structured method, route template, status and duration logs. No request bodies or participant identifiers are logged by the application middleware.

[Routes](../../apps/api/routes.py) depend on a [repository](../../apps/api/repository.py). [Services](../../apps/api/service.py) call the unchanged domain and build [typed responses](../../apps/api/schemas.py). The [application factory](../../apps/api/main.py) owns pool lifetime and error handling. CORS permits only the local development and browser-test origins. This is a synthetic workspace with no authentication, role enforcement, approval, rejection or publication endpoint. The [permissions matrix](../product/requirements.md#permissions-matrix) remains the requirement for subsequent operational work.
