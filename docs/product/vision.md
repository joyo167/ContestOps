# Product vision

## Motivation

An unexpected series of wrong answers could reflect a difficult problem, a faulty test case or a judge outage. A complaint is a reason to investigate. It does not establish which explanation is correct. ContestOps should help organizers reconstruct what happened while a contest is still running.

## Users and their questions

| User | Question |
| --- | --- |
| Coordinator | Which incidents need attention, and what is their potential scope? |
| Judge or problem setter | Which submissions and verdict versions support this interpretation? |
| Support staff | Are several participants reporting the same issue? |
| Authorized reviewer | What evidence and policy justify a decision, and what would change under a simulation? |
| Operator | Is the source healthy, and how current is our view? |

## Initial investigation path

Start with a narrow investigation path. Use synthetic data until real access is authorized. Read an allowed contest through a controlled adapter, show verdict history and freshness, attach a complaint to an incident and let a reviewer record a disposition with its supporting evidence. A second reviewer should be able to reconstruct the decision later, even if the source verdict changes.

First build a deterministic [private score simulation](scoring-specification.md) from supplied observations. Use the [Problem C investigation](reference-scenario.md) as the worked case. Incident Detail will be the first full-stack interface, followed by durable processing and transactional human review. Statistical anomaly detection comes later. These capabilities are still in design.

## Core capabilities and boundaries

- Put contest activity and complaints on a common timeline. Keep duplicate reports traceable to their individual sources.
- Distinguish direct observations, detected anomalies, model suggestions and human conclusions.
- Preserve version references, provenance and review history. Mark gaps and stale inputs explicitly.
- Keep manual search, case management and review usable when AI is unavailable.
- Keep simulated outcomes isolated from official records. The initial integration has no write path to the judge.

**Human authority is mandatory.** Only an authorized person may decide how a sensitive case is resolved. An internal approval applies only to a private simulation. The backend and AI workers must never execute participant programs. ContestOps must never automatically modify external results. Any official action remains outside the initial product. A model or agent must never modify official contest results.

## Longer-term possibilities

Evaluate anomaly detection against labeled simulation scenarios. Compare complaint classification and semantic clustering with manual triage. Explore retrieval of relevant policy and past cases, then test whether local language models can cite reliable evidence and abstain when uncertain. Investigate read-only MCP tools, supervised agents and model performance monitoring only after their inputs and permissions can be checked.

A useful outcome would be a case that another organizer can independently verify. How to measure investigation effort, missed incidents and reviewer confidence remains open.
