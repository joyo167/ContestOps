# RTL Judge source comparison

Reviewed read-only at `2311e172167d70502293f61c25d2e879b0fcb6fe`. Evidence comes from `prisma/schema.prisma`, `prisma/migrations/20260625043635_add_contests/migration.sql`, the submissions and standings handlers under `src/app/api/contests/[id]/`, the contest queue and `judge-service/src/index.js`. No deployed behavior, exported records, credentials or real submissions were examined.

The comparison target is the database-backed GET standings handler. The contest worker updates Redis using a different calculation. Do not combine those sources. The [approved ContestOps policy](../../docs/product/scoring-specification.md) is unchanged.

| Subject | Classification | Source behavior and boundary |
| --- | --- | --- |
| Contest identity | Verified compatible at source level | Use Contest.id with published status and contest-scoped references. |
| Problem identity | Compatible through explicit conversion | Use ContestProblem.problemId within contestId. Display letters come from orderIndex and are unsuitable as stable IDs. |
| Participant identity | Compatible through explicit conversion | Use a consistent synthetic pseudonym for each userId. The standings response omits unranked players. A separate registry is required. |
| Submission identity | Verified compatible at source level | ContestSubmission.id identifies one attempt. Check contestId, userId and problemId. |
| Submission timestamps | Compatible through explicit conversion | TIMESTAMP(3) and JavaScript dates give milliseconds. Accept explicit UTC milliseconds and scale exactly to microseconds. Never round a higher-precision input. |
| Contest clock | Requires deployment verification | POST checks inclusive start and end before insertion. GET uses startTime and stored submittedAt. Verify UTC interpretation, drift and boundary behavior in deployment. |
| Verdict vocabulary | Compatible through explicit conversion | Worker outcomes include AC, WA, CE, RE and TLE. Only AC and WA are supported settled inputs. Other outcomes are rejected. |
| Pending behavior | Incompatible | GET counts every earlier non-AC, including pending. ContestOps rejects an unsettled freeze, including pending after a solve. |
| Rejudging | Missing upstream capability | The worker updates the submission in place. No ordered rejudge export or trustworthy replacement evidence was found. |
| Attempt numbering | Compatible through explicit conversion | POST uses count plus one per user and problem in the contest. Concurrent duplicates are possible. Validate gapless numbering and use submission IDs for identity. |
| GET penalty | Verified compatible at source level | Floor each first AC's elapsed minute, then add 20 for every strictly earlier non-AC on the supported subset. Points and penaltyMins do not drive this route. |
| Worker penalty | Incompatible | Redis updates use processing time, a check for another AC and 20 × (attemptNum − 1). Completion order can change the credited solve. |
| Multiple acceptances | Verified compatible at source level | GET keeps the earliest submitted AC per pair and credits one solve. |
| Same-time attempts | Compatible through explicit conversion | Equal-time failures are free. Simultaneous ACs have the same score. RTL provides no stable tied AC pointer, so the bytewise pointer is local only. |
| Ranking ties | Incompatible | GET sorts by solves and penalty only. ContestOps adds bytewise ID order. The comparison adapter rejects tied totals. |
| Unsolved participants | Verified compatible at source level | Despite a comment about attempts, only users initialized from an AC enter the result. Unsolved pairs add zero. |
| Leaderboard inclusion | Compatible through explicit conversion | GET slices to 100 after ranking. ContestOps compares full boards first. Comparable output rejects more than 100 ranked players. |
| Verdict history | Missing upstream capability | Current mutable verdict and attemptNum cannot establish event identity, revision order or a freeze epoch. |
| Full export | Missing upstream capability | GET submissions is session scoped and grouped by problem. GET standings is an aggregate. Neither provides a consistent contest-wide history. |

## Supported experiment

[The offline adapter](../rtl_v1.py) consumes [one synthetic projection](scoring-v1.json) with format `rtl-synthetic-v1`. It requires a complete synthetic manifest with user and problem IDs, count, epoch and explicit event history alongside source-shaped submission fields. These supplements are deliberately supplied by the fixture author. No event ID, revision or outcome is inferred from attemptNum or invented by the adapter. The fixture is never requested from RTL Judge. Extra fields including code are rejected.

`snapshot` validates and freezes the subset. `comparable_board` uses the existing Python scorer and refuses ambiguous rankings or truncation. The [differential tests](../../tests/unit/test_rtl.py) check hand-derived GET expectations, including Ben's uncharged simultaneous failure, Ada's same-minute failure and later AC, Cam's zero-solve exclusion and pending, timing, tie and export failures. These are static source comparisons. No upstream service was executed. See [future export requirements](export-requirements.md).
