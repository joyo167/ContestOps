# Product vision

## Motivation

An unexpected series of wrong answers could reflect a difficult problem, a faulty test case or a judge outage. A complaint is a reason to investigate. It does not establish which explanation is correct. ContestOps should help organizers reconstruct what happened while a contest is still running.

## Users and their questions

| User | Question |
| --- | --- |
| Participant | How can I report a problem privately and find my receipt? |
| Problem setter | Which evidence supports a proposed correction to my assigned problem? |
| Reviewer | Can I reconstruct the investigation and decision from authorized history? |
| Contest director | Is this private simulation eligible for a decision, and what rationale supports it? |
| Public visitor | What can I learn from a sanitized synthetic demonstration? |

## Initial investigation path

Start with a narrow investigation path. Use synthetic data until real access is authorized. Read an allowed contest through a controlled adapter, show verdict history and freshness, attach a complaint to an incident and let the assigned problem setter propose a correction. A contest director can approve or reject an eligible private simulation with a rationale. A reviewer should be able to reconstruct the decision later, even if the source verdict changes.

First build a deterministic [private score simulation](scoring-specification.md) from supplied observations. Use the [Problem C investigation](reference-scenario.md) as the worked case. Incident Detail will be the first full-stack interface, followed by durable processing and transactional human review. Statistical anomaly detection comes later. These capabilities are still in design.

## Core capabilities and boundaries

- Put contest activity and complaints on a common timeline. Keep duplicate reports traceable to their individual sources.
- Distinguish direct observations, detected anomalies, model suggestions and human conclusions.
- Preserve version references, provenance and review history. Mark gaps and stale inputs explicitly.
- Keep manual search, case management and review usable when AI is unavailable.
- Keep simulated outcomes isolated from official records. The initial integration has no write path to the judge.

**Human authority is mandatory.** The [permissions matrix](requirements.md#permissions-matrix) reserves both decisions for contest directors. AI agents may investigate and recommend within scope. The backend and AI workers must never execute participant programs. ContestOps must never automatically modify external results. Any official action remains outside the initial product. A model or agent must never publish or change standings, including private ones.

## Longer-term possibilities

Evaluate anomaly detection against labeled simulation scenarios. Compare complaint classification and semantic clustering with manual triage. Explore retrieval of relevant policy and past cases, then test whether local language models can cite reliable evidence and abstain when uncertain. Investigate read-only MCP tools, supervised agents and model performance monitoring only after their inputs and permissions can be checked.

A useful outcome would be a case that another organizer can independently verify. How to measure investigation effort, missed incidents and reviewer confidence remains open.
