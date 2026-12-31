# Synthetic scoring specification

This ICPC-style policy governs [Phase 1](../engineering/phase-1-plan.md). It is a selected synthetic convention. Compatibility with RTL Judge remains unknown until its source and deployed behavior are independently reconciled, including clock precision, verdict categories and tie rules.

## Vocabulary

| Term | Meaning in this policy |
| --- | --- |
| Submission | A participant sends a solution for a contest problem at a source timestamp. |
| Attempt | The stable contest-scoped record of one submission. Repeated deliveries refer to the same attempt. |
| Verdict | One judgment of an attempt, such as accepted (AC) or wrong answer (WA). Pending is unsettled. |
| Verdict revision | An immutable version of that judgment with source order and provenance. A revision adds no attempt. |
| Score | Participant totals for solved problems and penalty minutes. |
| Rank | One-based position on the ordered displayed board. |
| Snapshot | Frozen membership of attempts and selected verdict revisions with contest clock, scoring policy and input epoch. |
| Proposed correction | A versioned hypothesis describing a change, its scope and supporting evidence. |
| Re-execution | A trusted judge runs a submission again to establish a new outcome. Outside ContestOps. |
| Score simulation | Recalculate standings with supplied outcomes substituted in a private copy of a snapshot. |
| Human decision | A [contest director's](requirements.md#permissions-matrix) recorded approval or rejection of an eligible private simulation version with rationale. It has no external effect. |

## Freeze the inputs

1. Validate contest, participant and problem identity, contest start, attempt ID and submission instant. Normalize timestamps to a common timeline without rounding. Reject missing offsets for absolute times, negative elapsed times, unsupported precision and unknown verdict states. The initial case uses AC and WA as settled values. Additional settled codes need an explicit mapping. Synthetic relative times must have explicit units.
2. Collapse identical original deliveries by scoped attempt and revision identity. Conflicting participant, problem, submission time or same-version verdict is an integrity error. Quarantine the conflict and block finalization. Distinct IDs remain distinct attempts even at the same instant.
3. For each included attempt select the latest authoritative revision known at the freeze boundary using source revision order. Retain older versions. Never break an unresolved conflict by arrival time. Missing revisions needed to establish order, missing outcomes and pending attempts make the snapshot incomplete, even after a solve.
4. Pin the membership and versions. Late revisions cannot mutate a frozen board. A relevant change advances the input epoch and requires a new snapshot and simulation before either decision. See [ADR 010](../decisions/010-snapshots.md).

## Calculate a board

Group by contest, participant and problem. Find the earliest **submission instant** with AC, ignoring worker completion time. Compare at full precision first. An exact tie between ACs can use the smallest stable attempt ID for the evidence pointer. Keep all later attempts.

For each solved pair, award one solve and add

**floor((first AC instant − contest start) / one minute) + 20 × earlier settled non-AC attempts.**

Count every settled non-AC strictly before that instant, including failures within the same displayed minute. Equal-time failures contribute zero. Repeated ACs add nothing. Without an AC the pair contributes zero solves and zero penalty. Sum the per-pair integers without rounding the aggregate again.

Display only participants with at least one solve. Order by solves descending, penalty ascending, then stable participant ID ascending. For reproducible synthetic ties use canonical string IDs in bytewise UTF-8 order, independent of names and locale. Assign consecutive ranks even on equal scores. An empty settled board is valid.

## Compare complete boards

Derive the affected IDs from the frozen scope of the correction, independently of candidate input. For a whole-problem correction include **every** attempt on that problem, even unchanged outcomes and attempts after a solve. Require one settled candidate per affected ID bound to the same contest, snapshot, attempt revision and proposal version. Reject duplicate entries even if identical, foreign IDs, mismatches and omissions. Check multiplicity before constructing a lookup.

Preserve unaffected attempts exactly. Substitute only candidate verdicts, never identity or time. Score both complete boards independently. Join on the union of participant IDs, showing absent ranks explicitly. Report retained participants' score and rank changes, entrants and departures separately. Count a changed rank for a retained participant when the ordinal differs. A participant can move without a verdict change. Only then extract top-100 views and compare membership at the cutoff.

For a [custom hypothetical](../architecture/phase-2-api.md#custom-hypothetical-input), the organizer explicitly assumes all unedited verdicts remain as observed. The server materializes these candidates before invoking the same complete-set validator. This assumption supplies no trusted evidence. A correction batch with an omitted candidate remains incomplete. Custom results can never be approved or published.

Incomplete inputs permit diagnostics only. Block final impact claims, approval and rejection. Hypothetical outcomes establish conditional arithmetic only. Genuine replacement verdicts require a trusted judge. No backend or AI worker may run participant programs or publish external results. See the [worked investigation](reference-scenario.md) and [review transaction](../architecture/data-flow.md).
