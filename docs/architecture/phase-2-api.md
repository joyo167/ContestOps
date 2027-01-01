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
| POST | I/scenarios | Recalculate a transient hypothetical against the original or another compatible input set |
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

The predefined simulation route accepts only the current snapshot, a proposal belonging to that incident and optional mode `private`. One immutable run per contest and proposal makes repeats safe. The server loads candidates itself. A missing resource returns 404, stale inputs or missing trace 409, invalid requests, blocked coverage and ambiguous interpretations 422, and database unavailability 503. Error bodies contain code, message and request_id. Match X-Request-ID to structured method, route template, status and duration logs. No request bodies or participant identifiers are logged by the application middleware.

## Custom hypothetical input

POST to `/api/v1/contests/{contest}/incidents/{incident}/scenarios`. Use the current `I/evidence` response for the snapshot, problem and source references. The following example runs the first Logic Sprint case from the shell using the same base URL as above.

```sh
curl -fsS "$base/incidents/inc-001/evidence" | .venv/bin/python -c '
import json, sys
e = json.load(sys.stdin)
a = next(a for a in e["attempts"] if a["attempt"] == "s4")
print(json.dumps(dict(contest="synthetic-1", incident=e["case"]["incident"],
    snapshot=e["snapshot"]["snapshot"], problem=e["case"]["problem"],
    overrides=[dict(attempt="s4", revision=a["revision"], event=a["event"], verdict="AC")])))' |
curl -fsS -H 'Content-Type: application/json' --data-binary @- "$base/incidents/inc-001/scenarios"
```

The strict request accepts a list of unique overrides with AC or WA. An empty list replays the original. Optional `reference` contains a second input object with its own contest, snapshot, incident, problem and overrides. Both must match the URL, frozen evidence and investigation scope. Arbitrary scores, roles, proposal IDs and extra fields are rejected. A missing incident returns 404. Invalid shape, unsupported verdicts, ambiguous rules and missing traces return 422. Duplicate IDs, stale or foreign inputs, unknown attempts, wrong problems, revision or source-event mismatches and incomplete frozen histories block scoring with 409.

The server reconstructs and fingerprints the complete snapshot. It derives all affected attempts independently and explicitly supplies the original revision and verdict for each untouched attempt **only on this route**. It scores each requested board with Phase 1 and compares the union of ranked participants. Direct impact comes from verdict differences between the two requested sides. The server rechecks freshness before returning. `calculation_ms` measures validation of overrides, candidate construction, scoring and comparison after snapshot reconstruction. It excludes database reads, HTTP and rendering.

The response includes `mode=hypothetical`, `scenario`, optional reference identity (null for original), `snapshot`, `covered`, timing, `changes` and `impact`. The original field of each change is the selected left side. Scenario identity hashes the scoped snapshot, investigation, problem and ordered override set. The snapshot binds exact revisions. List order and local names do not affect identity. No proposal, candidate, audit record or stored run is created. This identity grants no approval or publication rights.

[Routes](../../apps/api/routes.py) depend on a [repository](../../apps/api/repository.py). [Services](../../apps/api/service.py) call the unchanged domain and build [typed responses](../../apps/api/schemas.py). The [application factory](../../apps/api/main.py) owns pool lifetime and error handling. CORS permits only the local development and browser-test origins. This is a synthetic workspace with no authentication, role enforcement, approval, rejection or publication endpoint. The [separate private API](operations.md#rest-resources) enforces the [permissions matrix](../product/requirements.md#permissions-matrix).
