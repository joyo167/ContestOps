# Product requirements

**Phase 0J design baseline for external review.** The [vision](vision.md) describes the investigation path. The initial data source is synthetic. No requirements have been verified against a running application. Later capabilities need their own phase approval.

## Functional requirements

| ID | Required behavior | Example verification |
| --- | --- | --- |
| F1 | Import permitted contest, submission and verdict observations through a read-only adapter. | Replay a batch and confirm that a changed verdict retains its predecessor. |
| F2 | Show activity by contest, problem and verdict, including source freshness. | Reconcile counts against a small synthetic contest with a late event. |
| F3 | Let staff link complaints, incidents and evidence without losing the original reports. | Link two complaints to one incident and inspect both sources. |
| F4 | Record the authorized reviewer's private simulator decision, rationale, time and evidence versions atomically with an audit entry. | Reconstruct a decision after a newer observation arrives. |
| F5 | Calculate deterministic original and trial standings before AI. Require complete candidate coverage and unchanged frozen observations. | Reproduce the [worked comparison](reference-scenario.md) under the [scoring specification](scoring-specification.md). Reject missing, duplicate or foreign results. |
| F6 | Expose processing health and, when enabled, model evaluation history. | Distinguish a delayed import from an unavailable model. |
| F7 | In Phase 4, flag statistically unusual patterns separately from score simulation. | Compare alerts with labeled synthetic events and inspect false alarms. |
| F8 | Suggest complaint categories, cluster related reports and retrieve applicable rules with versioned citations. | Compare against manual groups and confirm denied documents stay invisible. |
| F9 | Present evidence-backed findings, uncertainty and investigation history. | Withhold an unsupported correction in the ambiguous trace case. |

## Non-functional requirements

- **N1** — Define a reproducible local workflow and automated checks for each implemented slice. Use small synthetic inputs and document prerequisites.
- **N2** — Support keyboard navigation, readable contrast, responsive layouts and light, dark and system themes. Convey status independently of color.
- **N3** — Measure memory, latency and processing lag on named workloads against the [proposed capacity targets](../engineering/capacity-plan.md). Document units, environment and limitations.

## Business constraints

- Personal expenditure must remain ₹0. No paid services or paid external AI APIs. Azure for Students requires separate authorization and [cost review](../architecture/deployment.md#cloud-gate). No paid subscriptions or billing changes.
- Local development must accommodate an 8 GB Apple Silicon Mac. Cloud access cannot be required for the basic workflow.
- The first integration must be read-only. A human retains authority over sensitive contest decisions. Approvals affect private simulations only. ContestOps must never automatically change external results. A trusted judge must establish genuine replacement verdicts.

## Security requirements

- **S1** — Enforce contest and role permissions at the application boundary. Test denied access across contests and for unauthorized reviews.
- **S2** — Restrict adapters and investigation tools to approved operations and data. Treat judge payloads, complaint text and retrieved instructions as untrusted input.
- **S3** — Keep credentials out of source, logs and model context. Separate rights to submit, review and inspect audit history. Define how audit changes are detected.
- **S4** — Never execute arbitrary participant submissions in backend or AI workers. Restrict investigation tools to the [permitted operations](../architecture/ai-architecture.md#tool-policy).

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

1. Where do RTL Judge source and deployed rules differ from the synthetic policy, including revision order and ties?
2. What read permissions, identifiers, timestamps, rate limits and replay guarantees can RTL Judge provide?
3. Who can see complaint text, close a case or reopen it? Which actions require a second reviewer?
4. How long can evidence be kept, and how should deletion requests interact with audit obligations?
5. Which workloads, accessibility checks, recovery objectives and error tolerances define release readiness?
6. What labeled examples can be used with permission, and what evidence would justify adding AI to the manual workflow?
