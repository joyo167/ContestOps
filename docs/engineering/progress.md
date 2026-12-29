# Engineering progress

**Phase 0J — design documented and submitted for external review.** Phase 1 has not started. The [roadmap](roadmap.md) describes future releases.

Coverage records material discussed through the external teaching workflow. Independent mastery remains **unverified** throughout Phase 0. Documentation checks, learning coverage and application verification are separate. Use [worked explanations](../learning/README.md) and update each status only against evidence.

| Phase | Task | Learning status | Implementation status | Verification status | Evidence | Remaining work |
| --- | --- | --- | --- | --- | --- | --- |
| 0A | Repository foundation | Unverified | Foundation completed | Layout, links, ignore rules and initial push checked | [Inventory](environment.md), [repository map](../../README.md), [conventions](../../CONTRIBUTING.md), [instructions](../../AGENTS.md) | Recheck dependency compatibility in Phase 1 |
| 0B | Product requirements | Covered | Documented | Product review pending | [Vision](../product/vision.md), [requirements](../product/requirements.md) | Confirm open policy questions |
| 0C | System design fundamentals | Covered | Documented | Design review pending | [Context](../architecture/system-context.md) | Reconcile future judge boundary |
| 0D | Networking and API contracts | Covered | Documented | No API tests yet | [REST flows](../architecture/data-flow.md) | Review retry windows and error semantics |
| 0E | Database engineering | Covered | Documented | No schema or database tests | [Relational model](../architecture/database-design.md) | Review integrity and locking |
| 0F | Software architecture | Covered | Documented | No code yet | [Components](../architecture/component-design.md) | Review module contracts |
| 0G | Queues and workers | Covered | Documented | No worker tests yet | [Job lifecycle](../architecture/background-processing.md) | Measure leases and contention later |
| 0H | Capacity estimation | Covered | Estimates documented | Arithmetic only | [Capacity plan](capacity-plan.md) | Benchmark in later phases |
| 0I | Reliability and security | Covered | Documented | Exercises pending | [Failure matrix](../architecture/reliability-security.md) | Agree on recovery objectives |
| 0J | Initial engineering design | Covered | Submitted for external review | Review pending | [Architecture](../architecture/overview.md), [decisions](../decisions/README.md), [visual direction](../design/design-principles.md), [worked case](../product/reference-scenario.md) | Review the Phase 1 contract |
| 1 | Deterministic scoring and evidence | Not started | Not started | Not started | [Plan only](phase-1-plan.md) | Await explicit authorization |
