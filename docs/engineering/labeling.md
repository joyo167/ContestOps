# Complaint labeling policy v1

Assign the participant's reported symptom or explicit request. Never infer whether a checker, contestant or organizer is at fault. Severity describes reported impact separately. High means a reported block or widespread impact, medium means impaired progress and low means an informational request. Never derive priority from a predicted topic or emotional tone.

| Topic | Include | Contrast |
| --- | --- | --- |
| Statement | Which edge samples reset? Examples, limits, conflicting interpretations | Simulator hung on reset belongs to Execution |
| Verdict | My waveform agrees but I got WA. Disputed completed results, reproducibility | A missing verdict goes to Execution |
| Execution | Queue stuck, compiler crashed, worker unavailable, resource limits during processing | A disputed completed timeout goes to Verdict |
| Standings | AC missing from board, ranking or penalty discrepancy | Arguing that WA should be AC goes to Verdict |
| Access | Login loop, private problem invisible, registration denied | Open statement with missing specifications goes to Statement |
| Other | Hint request, certificate, general scheduling and logistics | Unreadable or unexplained text needs human review |

Prioritize the requested remedy. For a single causal chain use the last observed symptom. For example, if a login now works but the board omits an AC, use Standings. If unclear, a current access block takes precedence over an inferred processing problem, unfinished work over a speculative verdict, and an explicit interpretation question over a conjectured bug. Two unrelated requests, conflicting evidence or an unclear phrase such as “score broken?” require manual review. Keep unresolved cases unscored. An operator may escalate even a clear classification for urgent impact. Never resolve reports from model output.

## Review workflow

Generate the corpus and copy IDs and text alone to a restricted review sheet. Have two reviewers independently record topic, impact, uncertainty and reasoning before seeing predictions. Adjudicate disagreements, record reviewer identities privately and issue a new version with a change log. Recheck family membership, duplicates and split hashes. Retain v1 for paired comparisons. The synthetic source has one AI author and no independent human annotation.

## Predeclared comparison

Use one fixed seeded shuffle of 20 contest families, with 14 for training, three for validation and three for test. Each contains a distinct scenario per topic and five reports per scenario. Compare macro F1 on validation, breaking ties by declaration order. Fit temperature scaling on grouped out-of-fold training predictions for probabilistic models. Treat LinearSVC margins as uncalibrated. Use thresholds 0.4 through 0.95 in steps of 0.05. Maximize validation coverage subject to at least 20 suggestions, at most 10% incorrect among those suggested and zero wrong suggestions on high-impact reports. Otherwise abstain on all. Require two meaningful terms, known topic evidence and a top-two gap of 0.15. Keep manual review for ties, explicit uncertainty, conflicting routes or insufficient support. Inspect final and separately authored challenge data only after freezing. Report uncertainty from resampling entire contest families. These small samples cannot certify safety.
