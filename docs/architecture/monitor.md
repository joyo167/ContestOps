# Synthetic replay and statistical evidence

The [lab guide](../engineering/phase-4.md) gives commands, measured outcomes and failure cases. [ADR 018](../decisions/018-statistical-monitor.md) records the operational choice.

## Source model

[Generator v1](../../integrations/simulator/tape.py) takes an integer seed (default 41), population (40), problems (3–26), duration (60 minutes, minimum 10) and target attempts per person (8). Seven named-by-index Python Random streams separate ability, scheduling and selection, outcome, transport, judge, reporting and injection. Seed plus stream index initializes each. Schedule generation precedes problem selection. A changed result can affect later problem choices. IDs follow deterministic submission order. All values are synthetic assumptions with no calibration against actual people.

- Ability is Gaussian with mean 0 and SD 0.72. Activity is the rounded target multiplied by a lognormal draw with log mean −0.125 and log SD 0.5, minimum one attempt. Time is a contest fraction sampled from a 16% Beta(2,12) start burst, 14% Beta(16,2) closing burst and 70% uniform component.
- Selection weights start at 1, drop to 0.35 after a solve and add 1.2 for returning to the last unsolved problem. AC probability is logistic of ability + 0.36 − 0.22 times the zero-based problem index + 0.31 per failure up to four. Repeated submissions can follow a solve. Source outcome feeds simulated behaviour immediately, even if transport is delayed. This is a simplified behaviour model.
- Queue time is exponential with rate 2 per second. Processing is lognormal with log mean −0.2 and SD 0.55. Transport lag is exponential with rate 1.3 plus an independent 0.4% chance of a 32–95 second uniform delay. These are stylized service times without a finite-server scheduler.
- Reporting probability is 0.003 after AC and 0.035 after WA. A report gets an 8% repeat chance. Reports start 1–25 seconds after the verdict with a two-second offset per repeat. These mechanisms create clustered activity.
- C changes statement version one third into the contest. The explicit rule counts overlapping 101 patterns. The [existing domain witness](../../packages/domain/traces.py) yields 00101 for input 10101 and observes 00100 with a reset, first diverging at clock five.

## Exercises and ground truth

The first third of the clock precedes interval injections. Unless specified, the injection ends at 60% of duration. Completion, transport and a return to normal can lag. The hidden ledger records the intervention interval, including any wait until the first affected submission.

| CLI case | Mechanism |
| --- | --- |
| healthy | Natural variability without a fault |
| hard | C difficulty increases by 3 throughout. This is a healthy control. |
| checker | Flip 93% of otherwise accepted C attempts to WA through 80% of duration. |
| overlap | Same flip probability during the shorter interval, with the clock-five disagreement as source evidence. |
| ambiguous | C v2 omits overlap semantics. Conflicting interpretations turn 55% of otherwise accepted C attempts into disagreements with two reports each. |
| slow | Add 10 to 55 seconds of growing wait on all active problems. |
| duplicate | Redeliver each verdict in the first two affected minutes twice, 2 and 4 seconds after delivery. |
| flood | Emit two reports for 85% of C submissions in the interval. |
| spam | One C reporter sends 32 messages about the same attempt. |
| correction | Revise the first affected C verdict at recovery. The independent scoring preview detects stale identity. |
| outage | Delay about 52% of outcomes across problems until 1–40 seconds after intervention ends. |
| recovery | Transient checker increase on C followed by normal probabilities. |
| checker+slow, checker+duplicate, flood+outage | Combined interventions share the same time bounds, using the longer checker interval when present. |

[Export](../../intelligence/quality.py) writes versioned manifest, membership registry, statement and rule documents, complaint and event JSONL with original offset, quarantine and quality counts. The SHA-256 fingerprint covers normalized configuration and documents then the ordered JSON events with line breaks. Event fields are contest, stable source id, kind, attempt, synthetic person, problem, submitted, occurred, arrived, statement version, revision, verdict, queue, latency and detail. Time is measured in virtual seconds at millisecond precision. Initial submissions have revision zero. Verdicts start at one. A later source revision supersedes the previous statistical contribution.

The separate [evaluation workflow](../../intelligence/evaluation/study.py) collects cause, opaque fault ID, scoped attempts, onset, recovery and expected response through an optional callback. The generator returns no truth object on its tape. The application never requests labels. The operational store and detector have no truth columns, filenames, exercise names or label inputs. Local ignored evaluation files require a trusted machine owner. Future consumers must only receive the authorized as-of projection. Never pass source code, scenario arguments, seed-derived identifiers, final outcomes, future complaint totals, stored future rows or investigation decisions as predictive features.

## Time and data quality

The virtual clock orders by arrival then event ID by default. Event-time mode orders by occurrence then ID for offline inspection. Pausing freezes the cursor, stepping exposes one delivery, and restart preserves the original schedule. Real processing duration is measured separately. The CLI can advance without sleeping. The web clock uses elapsed database time multiplied by a selected speed. Preparation runs through the durable worker. The API reveals only the reached prefix, including a sequence cutoff for same-instant steps.

Validate identifiers, finite ordered timestamps, durations, supported AC/WA verdicts, scope, statement references and contiguous revision chains. A complaint or verdict must bind the submission's identity and timestamp. Identical redeliveries preserve provenance separately. Disagreeing IDs or logical revision collisions quarantine the conflict. Missing final membership is reported. Invalid or incomplete tapes block worker installation. This is a closed synthetic source validator. Accepting arbitrary uploaded records would require separate parsing, source authentication and incremental conflict handling.

## Features and detector mathematics

[Windows](../../intelligence/windows.py) are left-closed, right-open intervals of 120 virtual seconds scoped by contest and problem. All contributions use submission time, including related complaints. At end + 30 seconds the watermark seals a version using only delivered observations. Missing evidence leaves an attempt pending. A judgment that arrives first waits for membership and its earlier versions. Late changes are republished on the next 120-second watermark, including affected baselines and simultaneous deviations. Earlier versions survive. Before finalization the monitor shows a provisional prefix. The feature availability field applies to every value in the row.

For each bucket, total counts unique submissions. Settled counts the latest contiguous delivered AC or WA per attempt. Pending = total − settled. AC = settled − WA. Rates use settled, except complaint rate uses total attempts. People and reporters are distinct per window. Repeated reports contribute individually. Median service, nearest-rank P95 service and median queue seconds use selected verdicts. Empty denominators yield missing values. Age is bucket end relative to contest start. Peers counts simultaneous problems with WA at least 25 percentage points above their pooled history. The exploratory baseline can show fewer than five previous windows while warming up. Detector eligibility is stricter.

The [handbook rule](../../intelligence/detectors.py) requires five prior completed windows with at least 100 pooled settled attempts. Let b = sum(WA) / sum(settled) over those windows. Require at least 30 current settled attempts and current WA share ≥ b + 0.25 in two consecutive windows. Freeze b at the first change. Empty or sparse current windows break confirmation and cannot prove recovery. Empty historical windows count in elapsed history but add no denominator. Missing baseline produces insufficient evidence. One qualifying window is suspicious. Two confirm one signal, followed by recovering and recovered after two eligible below-threshold windows. Insufficient observations clear the consecutive count while preserving the last published state. A new eligible high after Recovering publishes Confirmed under the original key even across an interruption. Further highs alone do not publish revisions. A new eligible low after an interruption starts a fresh streak. After recovery suppress three more windows. Replaying changed history revises the same key or withdraws invalidated alerts with a new availability time.

The example pools 40/200 = 20%. Then 34/50 = 68% (+48 points) and 38/50 = 76% (+56 points). Five historical windows plus two observations end at 840 seconds. One alert becomes available at 870 seconds. A 4/5 sample is insufficient.

| Method | Statistic and rule |
| --- | --- |
| static | WA ≥ 80% with at least 30 settled attempts. Ignores history. |
| rolling | Single qualifying handbook window. |
| z | Compare WA to b plus max(0.10, 3 √[p(1−p)(1/H + 1/n)]), p = (prior WA + 0.5)/(H + 1), H historical and n current settled. |
| mad | Require at least three prior rates with ≥10 settled. Threshold is median + max(0.15, 4 × 1.4826 × MAD). |
| ewma | Start at first eligible pooled b. Each eligible rate gets 0.5 weight and the previous smoothed value gets 0.5. Signal at anchor + 0.18. |
| cusum | Reset negative accumulation to zero. Add rate − anchor − 0.08 and signal at 0.40. Recovery uses the per-window allowance. |
| complaints, reporters | Five prior windows. Require the larger of three times median and median + 6 reports or + 4 distinct reporters. |
| latency | At least three current settlements. Median queue + median service ≥ max(5 seconds, 3 × prior median sum) using populated history. |
| pending | At least three pending and ≥20% of attempts pending. |
| duplicates | At least five repeated delivery IDs. |

The history-based WA alternatives share the handbook sample floors. EWMA and CUSUM reset anchors after recovery. Floors and smoothing handle bounded proportions and zero variance. These are engineering screens without calibrated significance levels. [Grouping](../../intelligence/portfolio.py) opens an investigation on confirmation within one contest and problem, or across problems for infrastructure. At each watermark it applies all member updates together. Late findings can join during recovery. Each contributor retains its own key, detector, version, problem, state, availability, explanation and observations. A change to any member can publish a revision even when the group state stays constant.

Use Confirmed if any member remains confirmed, then Recovering if any is recovering. Otherwise at least one recovered member gives Recovered. Only an entirely retracted group is Withdrawn. A representative in the highest-priority state supplies the summary. Its identity may change while the investigation key and original problem for case links remain fixed. Contributor ownership survives closure so a late correction can reopen its original group. Independent new triggers after closure open separate investigations. See [regression cases](../../tests/unit/test_revisions.py).

## PostgreSQL and API

[Migration 005](../../database/migrations/005_monitor.sql) extends job kinds. replay_runs owns clock, membership scope and seed. replay_manifests stores provenance and source checks. observations preserves each delivery by sequence. feature_windows retains versioned metrics and source IDs. detector_configs and detector_executions bind the policy to each run. statistical_alerts holds human disposition. alert_revisions and alert_evidence keep states, metrics, severity, explanations and supporting references. recovery_events selects recovery and withdrawal records. alert_links requires the same contest and problem as a Phase 3 case.

Detector 1.1 uses the existing revision JSON and text array. Each contributor keeps frozen trigger windows, trigger-time comparisons, transition windows and any additional corrected windows. Recovery retains one or two consecutive samples. Renewed spikes retain the high sample. Withdrawal retains invalidating observations alongside the prior trigger. The aggregate array deduplicates references across the members' current evidence. The API omits raw ID arrays from the monitor response. The archived 1.0 shape still serves its original summary and drill-down. No historical rows are reconstructed or overwritten.

The [worker adapter](../../database/replay.py) computes outside the transaction. It validates and installs with COPY under existing lease and permission guards. Storage contains later observations to allow instant clock movement. Only the [as-of API](../../apps/api/monitor.py) is an authorized read surface. No SQL access is granted to browser clients. Raw database, worker and evaluation files remain trusted local resources. Superseded runs are retained in storage. A failed preparation is visible in System Health.

All paths below start with `/api/ops/{contest}`. [Session, CSRF and action-key rules](operations.md#authentication-and-permissions) apply. Directors and reviewers may read. Directors alone can write.

| Request | Contract |
| --- | --- |
| GET /monitor | Current replay status, virtual clock, freshness, visible windows and signal versions including disposition |
| GET /observations | Supply run, problem, bucket and offset. Optional alert and revision pin supporting evidence. Add contributor key and part (trigger, transition or corrections) with its problem and bucket to inspect a single observation window. The selected revision must be visible. Window reads also enforce the stored observation cutoff. Up to 50 rows plus one lookahead. |
| POST /commands with replay | Match previous run, provide seed and 40, 100 or 1000 participants. Returns 202 with durable worker status. |
| POST /commands with play, pause, speed, step, advance | Match current run. Use speeds 1, 5, 10, 30 or 60. Advance pauses at the selected offset. |
| POST /commands with acknowledge, dismiss_alert, link_alert, open_case | Require current run, visible alert and revision. Dismissal needs a rationale. Linking checks problem and contest. No score transaction is available here. |

Playback and dispositions share the [Phase 3 command transaction](../../apps/api/commands.py), including current authorization, audit and idempotency. New cases enter Open. Linking is available only for problems registered in the selected operational contest. Logic Sprint has A and C. Circuit Regional also has B. The replay holds its own synthetic A–C population and does not import replay participants into either contest.
