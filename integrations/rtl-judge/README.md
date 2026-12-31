# Synthetic snapshot interchange v1

The [importer](../../database/importer.py) reads a local UTF-8 JSON export. The upstream side is read-only. There is no judge connection, login, participant code field or execution path. Use only synthetic inputs. From the root after migrations run `.venv/bin/python -m database.importer integrations/rtl-judge/empty.json` for a safe replay of the [empty fixture](empty.json). The [seed](../../database/seeds/demo.py) wraps [Problem C](../../fixtures/problem-c.json) and the generated regional contest in this same envelope.

| Field | Contract |
| --- | --- |
| source | Literal `synthetic-v1` |
| title, minutes | Nonempty display title up to 100 characters and duration from 1 to 1,440 whole minutes |
| observed | Offset-aware observation timestamp with at most six fractional digits |
| problems | Problem ID to nonempty title, matching the snapshot registry |
| snapshot | Exact [Phase 1 record](../../fixtures/README.md) including contest, epoch, start, registries, attempts and revisions. No proposal, trial outcomes or trace in this field. |

Use 1–64 word characters or hyphens for path IDs. The source must provide stable per-contest attempt IDs, unique event IDs, positive gapless revision numbers and full cumulative history. The importer checks catalog identity, full precision, elapsed bounds, scope and completeness through the domain constructors. An older pending revision is allowed when a later settled verdict exists. The latest must be AC or WA.

The command prints a snapshot digest on success. Failures return a nonzero exit and JSON issue codes such as `foreign_contest`, `pending`, `conflicting_revision` or `conflicting_import`. Fix the upstream export and review the epoch before retrying. Every contest has one source in v1. Replaying the same envelope and epoch is safe. Preserve array and map order on replay. Changing an accepted payload requires a higher epoch, an observation at least as recent, unchanged catalog and complete earlier history. A short contest lock serializes import and trial persistence. All writes for one export share a transaction.

## Mapping still open

The Phase 2 [source compatibility matrix](compatibility.md) separates the GET and worker paths. The [offline v1 adapter](../rtl_v1.py) requires explicit synthetic history. [Upstream export requirements](export-requirements.md) remain open.

Read-only inspection of a local RTL Judge checkout at `2311e17` covered the Prisma ContestSubmission model and contest standings handler. The model exposes a scoped submission ID, contest, problem, user, submission time, attempt number and verdict. The handler chooses earliest AC, counts strictly earlier non-AC submissions and uses elapsed whole minutes plus 20 per failure. Its final comparison uses solves and penalty. These observations leave the following gaps.

- Attempt number does not establish a verdict revision sequence. An authoritative immutable event stream, epoch and retry contract are missing from the inspected surface.
- The handler uses JavaScript dates. Microsecond fidelity, pending and other verdict mappings, policy versions and stable bytewise ties require reconciliation.
- Export authorization, data minimization, statement versions, trace provenance and trusted replacement outcomes remain open. No live deployment or participant records were inspected. RTL Judge compatibility is unverified.
