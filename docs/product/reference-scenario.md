# Problem C investigation

This synthetic case separates three questions. What does the statement require? Which trace disagrees? What would the standings be **if** the supplied verdicts replaced the originals?

## Trace evidence

Problem C is a serial pattern detector. The applicable statement requires a pulse on the final clock of **every occurrence of 101, including overlaps**. Start with an empty history.

| Clock | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Input | 1 | 0 | 1 | 0 | 1 |
| Expected output | 0 | 0 | 1 | 0 | 1 |
| Faulty output | 0 | 0 | 1 | 0 | 0 |

Clocks 1–3 match. The final 1 of that match also starts the match at clocks 3–5. Both traces stay low at clock 4. At **clock 5**, the suffix is 101 again, so the expected pulse is 1. The observed 0 is the first divergence. Discarding all prefix state after the first pulse could explain it. The trace alone cannot establish the internal cause or which submissions would change.

**Ambiguous statement variant.** If the published version only says to detect 101, overlapping and non-overlapping interpretations can explain the two traces. Report the disagreement at clock 5, preserve both interpretations and request clarification from the problem authority. Assign no fault automatically. Withhold approval of an unsupported correction, even with complete trial results.

## Frozen synthetic attempts

Minutes are exact elapsed minutes from the same start. Player labels also serve as stable IDs here. Trial values are hypothetical. A trusted judge would have to establish real replacement outcomes.

| sid | player | problem | minute | original | trial |
| --- | --- | --- | ---: | --- | --- |
| s1 | Ada | A | 10 | AC | AC |
| s2 | Ben | A | 12 | AC | AC |
| s3 | Cam | A | 15 | AC | AC |
| s4 | Ada | C | 20 | WA | AC |
| s5 | Ben | C | 30 | AC | WA |
| s6 | Ada | C | 40 | AC | AC |
| s7 | Cam | C | 45 | WA | WA |

The frozen scope is all of C. The candidate must cover s4, s5, s6 and s7 exactly once each, including unchanged s6 and s7. The A rows above are carried forward for context. A duplicate, missing or foreign affected result blocks both final impact and approval.

## Hand calculation

Apply the [scoring policy](scoring-specification.md) per participant and problem before sorting.

| Player | Original penalty calculation | Trial penalty calculation |
| --- | --- | --- |
| Ada | A contributes 10. C contributes 40 + 20 for s4. Total 70. | A contributes 10. C contributes 20 for s4. Later AC s6 adds zero. Total 30. |
| Ben | A contributes 12 and C contributes 30. Total 42. | A contributes 12. C has only a failure, so adds zero. Total 12. |
| Cam | A contributes 15. C remains unsolved. Total 15. | Same 15. |

| Rank | Original player | Solved | Penalty | Trial player | Solved | Penalty |
| ---: | --- | ---: | ---: | --- | ---: | ---: |
| 1 | Ben | 2 | 42 | Ada | 2 | 30 |
| 2 | Ada | 2 | 70 | Ben | 1 | 12 |
| 3 | Cam | 1 | 15 | Cam | 1 | 15 |

| Impact measure | Derivation | Count |
| --- | --- | ---: |
| Affected C attempts | s4 through s7 | 4 |
| Changed verdicts | s4 and s5 | 2 |
| Changed ranks | Ada moves up one, Ben down one | 2 |
| Original solved pairs | 2 + 2 + 1 | 5 |
| Trial solved pairs | 2 + 1 + 1 | 4 |

Ada improves her penalty without gaining a solve. Ben loses a solve and still outranks Cam on penalty. There are no entrants or departures.

## Additional acceptance scenarios

The [Phase 1 unit suite](../../tests/unit/) exercises these scenarios with [synthetic fixtures](../../fixtures/README.md). Stale review checks verify version comparisons only. The approval service remains future work.

| Variation | Expected observation |
| --- | --- |
| Repeat an AC with a later attempt ID and later time | Both attempts persist. Only the first solve counts. |
| Shuffle input and replay an identical source revision | Same scores, evidence selection and ranks. A conflicting same-version payload blocks finalization. |
| WA at 10:01 and AC at 10:59 elapsed (minutes and seconds) | One solve and 30 minutes. Reversing those verdicts gives 10. |
| WA and two ACs at exactly 10:30 | One solve, 10 minutes, zero failures charged. Stable AC pointer regardless of input order. |
| A pending attempt follows an AC | Snapshot remains incomplete. |
| Remove a participant's sole AC | Departure with absent trial rank. Keep the original rank in the difference. |
| Replace a previously unsolved participant's WA with AC | Entrant with absent original rank. |
| Equal solve count and penalty | Ascending stable participant ID breaks the tie. |
| A third player overtakes two unchanged players | Report both indirect rank changes. |
| Rank 101 rises to 99 | Original rank 100 leaves the top 100 but remains on the full board. |
| Omit s6, repeat s7 or substitute s1 for s7 | Each invalidates coverage, including equal-length lists. No approval or final impact. |
| A newer s5 revision arrives after freeze | Old evidence stays readable. Advance the epoch and recompute against a new snapshot. |
| Submit approval from the old review screen | Reject as stale without changing the simulation or recording an approval. |
