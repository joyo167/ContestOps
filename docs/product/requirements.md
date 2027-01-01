# Product requirements

**Phase 0J design baseline after external architecture review.** The [vision](vision.md) describes the investigation path. The initial data source is synthetic. [Phase 2 checks](../engineering/phase-2.md) cover the local synthetic subset. The [private v0.2 workspace](../architecture/operations.md) enforces local identity and review permissions. Later capabilities need their own phase approval.

## Permissions matrix

Permissions are contest-specific and checked on the server for each action and resource. Deny unlisted actions by default. A title such as organizer, staff member or operator grants no contest permissions by itself.

| Role | Information access | Permitted actions | Approve or reject a private simulation? |
| --- | --- | --- | --- |
| Participant | Own complaint receipts and approved public information only | Submit private complaints and select their own submission | No |
| Problem setter | Authorized evidence for assigned problems only | Prepare assigned case evidence, propose a complete fixture, request simulation and submit for review | No, the setter role grants neither action |
| Reviewer | Authorized evidence, investigation history and decision history | Inspect and reconstruct cases and statistical signals read-only | No |
| Contest director | Authorized evidence, candidate results and versions needed for the decision in their contest | Manage cases, links, assignments, approved updates and failed job retries. Control replay and acknowledge, dismiss or link statistical signals. Request evidence or record a reasoned decision on an eligible private simulation | Yes, subject to all checks below |
| AI agent | Authorized evidence within the caller's scope and tool allowlist | Retrieve, investigate, summarize and recommend. Never publish or modify standings. | No |
| Public visitor | Sanitized synthetic demonstration data only | View the demonstration | No |

For **both approval and rejection**, require current contest director membership and permission in the target contest, complete evidence, complete candidate coverage, current versions and a recorded rationale. If a check fails, block the request without recording a decision. A blocked request is distinct from a director's reasoned rejection. A person with multiple roles must act under explicit director authority to decide. AI agents never inherit this authority, even when a director requests an investigation.

## Functional requirements

| ID | Required behavior | Example verification |
| --- | --- | --- |
| F1 | Import permitted contest, submission and verdict observations through a read-only adapter. | Replay a batch and confirm that a changed verdict retains its predecessor. |
| F2 | Show activity by contest, problem and verdict, including source freshness. | Reconcile counts against a small synthetic contest with a late event. |
| F3 | Support permission-checked links between complaints, incidents and evidence without losing the original reports. | Link two complaints to one incident and inspect both sources. |
| F4 | Record the contest director's decision, rationale, time and evidence versions in the [atomic decision transaction](../architecture/database-design.md#atomic-decision-transaction). | Reconstruct a decision after a newer observation arrives. |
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
- The first integration must be read-only. Only contest directors may approve or reject eligible private simulations. ContestOps must never automatically change external results. A trusted judge must establish genuine replacement verdicts.

## Security requirements

- **S1** — Enforce contest and role permissions at the application boundary. Test cross-contest denial, receipt ownership, problem assignment and director-only decisions.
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
- **A3** — Bound tool access, time and memory. Agents may never approve, reject, publish or modify standings.
- **A4** — Monitor quality and resource use. Test manual fallback during inference failure and when retrieval returns no relevant material.

## Open questions

1. Where do RTL Judge source and deployed rules differ from the synthetic policy, including revision order and ties?
2. What read permissions, identifiers, timestamps, rate limits and replay guarantees can RTL Judge provide?
3. Which resource grants allow access to private complaint text, linking reports, closing cases or reopening them?
4. How long can evidence be kept, and how should deletion requests interact with audit obligations?
5. Which workloads, accessibility checks, recovery objectives and error tolerances define release readiness?
6. What labeled examples can be used with permission, and what evidence would justify adding AI to the manual workflow?
