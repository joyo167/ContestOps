# Preliminary requirements

**Draft — requires external product and engineering review.** These are candidate requirements for future work. The [vision](vision.md) describes the proposed first release. Later capabilities need their own phase approval.

## Functional requirements

| ID | Proposed behavior | Example verification |
| --- | --- | --- |
| F1 | Import permitted contest, submission and verdict observations through a read-only adapter. | Replay a batch and confirm that a changed verdict retains its predecessor. |
| F2 | Show activity by contest, problem and verdict, including source freshness. | Reconcile counts against a small synthetic contest with a late event. |
| F3 | Let staff link complaints, incidents and evidence without losing the original reports. | Link two complaints to one incident and inspect both sources. |
| F4 | Record the authorized reviewer's decision, rationale, time and evidence versions. | Reconstruct a decision after a newer observation arrives. |
| F5 | In a later phase, flag suspicious patterns and simulate rejudge effects separately. | Compare a simulation with the original history and verify that history is unchanged. |
| F6 | Expose processing health and, when enabled, model evaluation history. | Distinguish a delayed import from an unavailable model. |

## Non-functional requirements

- **N1** — Define a reproducible local workflow and automated checks for each implemented slice. Use small synthetic inputs and document prerequisites.
- **N2** — Support keyboard navigation, readable contrast, responsive layouts and light, dark and system themes. Convey status independently of color.
- **N3** — Measure memory, latency and processing lag on named workloads before selecting capacity targets. Document units, environment and limitations.

## Business constraints

- Personal expenditure must remain ₹0. No paid services or paid external AI APIs. Future student credits require separate authorization and cost review.
- Local development must accommodate an 8 GB Apple Silicon Mac. Cloud access cannot be required for the basic workflow.
- The first integration must be read-only. A human retains authority over sensitive contest decisions. No model may modify official results.

## Security requirements

- **S1** — Enforce contest and role permissions at the application boundary. Test denied access across contests and for unauthorized reviews.
- **S2** — Restrict adapters and investigation tools to approved operations and data. Treat judge payloads, complaint text and retrieved instructions as untrusted input.
- **S3** — Keep credentials out of source, logs and model context. Separate rights to submit, review and inspect audit history. Define how audit changes are detected.

## Privacy requirements

- **P1** — Minimize collected participant fields. Review purpose, retention, deletion and permitted access before importing real data.
- **P2** — Keep private exports, embeddings and training material outside public source control. Label synthetic fixtures and isolate them from real contest records.
- **P3** — Redact personal information from diagnostics and shared evidence. Apply the same access scope to search results and citations as to source records.

## Reliability requirements

- **R1** — Recover from retries, duplicates and interruption without duplicating effects. Test a worker restart during an import.
- **R2** — Indicate partial coverage, stale data and source outages. Preserve access to previously stored evidence when the judge is offline.
- **R3** — Keep manual investigation and review available with inference disabled. A failed write must not appear as a completed decision.
- **R4** — Define backup and restore checks for evidence and review history before operational use.

## AI-specific requirements

- **A1** — Separate suggestions from observations. Link material claims to accessible evidence versions, flag conflicts and abstain when support is insufficient.
- **A2** — Record model, prompt, retrieval and dataset versions where applicable. Compare against simple baselines on held-out examples and report failure cases.
- **A3** — Bound tool access, time and memory. Reject attempts to trigger judge writes or approve a recommendation through model output.
- **A4** — Monitor quality and resource use. Test manual fallback during inference failure and when retrieval returns no relevant material.

## Open questions

1. Which contest formats, scoring rules and verdict transitions matter first?
2. What read permissions, identifiers, timestamps, rate limits and replay guarantees can RTL Judge provide?
3. Who can see complaint text, close a case or reopen it? Which actions require a second reviewer?
4. How long can evidence be kept, and how should deletion requests interact with audit obligations?
5. Which workloads, accessibility checks, recovery objectives and error tolerances define release readiness?
6. What labeled examples can be used with permission, and what evidence would justify adding AI to the manual workflow?
