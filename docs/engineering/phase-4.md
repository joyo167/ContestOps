# Phase 4 synthetic contest lab

## Reproduce the demonstration

Follow the [local runbook](phase-3.md#setup). Use `make install` and `make dev`. The app runs on loopback with one worker. Open http://127.0.0.1:5173/operations?view=monitor and sign in privately with a generated director account. Normal tabs share a session. The browser test database is separate.

1. Choose Logic Sprint. Prepare a replay or expand **Replay setup** and restart with seed 41 and 1,000 participants. Restart creates a new run and retains the older data. The monitor displays the latest run. Wait until Paused.
2. Step once and inspect the first delivery. Start or resume at 60×. Select Problem C and switch the chart between Submissions and Wrong answers. Pause to inspect exact window values. Each +5 min or +25 min button advances from the current position and pauses.
3. For a quick repeatable path from zero, use +25 min once. The first 20 minutes establish ordinary traffic. Between 20:00 and 36:00 the exercise rejects many otherwise accepted attempts. At 24:30 two complete windows confirm a change. At 25:00 the API returned 7,248 deliveries. The signal showed 94.9% then 100% WA against 45.7% from 449 historical settled submissions. The second window had 82 settled attempts. The plot's dashed series rolls forward while confirmation holds its pre-change reference fixed.
4. Open **Wrong-answer increase**. Compare the simultaneous problems. Open Supporting events and inspect source identities, occurrence and arrival times. Acknowledge, create an incident or link a matching incident. Inspect the entry in Incident Center and Audit History. A reviewer can read the monitor but has no control actions.
5. From 25:00 advance 25 minutes. The first normal window is visible at 38:30. Recovery is recorded at 40:30 and remains in Alert investigation. Open Statistical analysis for the tabular time series and choose a window for raw deliveries.

### Inspect a revision

Open **Alert investigation** at http://127.0.0.1:5173/operations?view=alerts. Choose a timeline button to pin that revision. Each Events button opens the source deliveries for one window. Supporting events opens the selected revision's combined references. Historical selections hide current actions. Seed 41 with 1,000 people gives the following reproducible observations. The old replay repeated the same 328 event IDs on every row.

| Revision | Available | Evidence for this state | Unique event IDs |
| --- | --- | --- | ---: |
| 1 · Confirmed | 24:30 | 20:00–22:00 had 74/78 WA (94.9%). 22:00–24:00 had 82/82 (100%). | 328 |
| 2 · Recovering | 38:30 | 36:00–38:00 had 27/68 WA (39.7%). | 138 |
| 3 · Recovered | 40:30 | The first eligible window plus 38:00–40:00 with 37/90 WA (41.1%). | 320 |

Each revision retains the original trigger separately, including the 45.7% reference and 70.7% threshold. The last count includes the 138 earlier recovery IDs and 182 additional IDs. To see independent contributors, restart with seed 4 and 1,000 people. At 35:00 the complaint surge has recovered and the wrong-answer increase is still confirmed.

The case is an investigation prompt only. Source approval still follows [human review](../architecture/operations.md#simulation-and-decision). There is no automatic verdict or standing change.

## Reproduce the data

Run commands from the repository root. The application uses standard-library simulation and statistics. Only `make eda` needs the optional locked analysis group (NumPy 2.6.0, pandas 3.1.2 and Matplotlib 3.11.2). The analysis uses scripts and a noninteractive plotting backend. No notebook state, SciPy or Seaborn is needed.

```sh
make generate
make replay SEED=41 CASE=duplicate THROUGH=1500
make detect SEED=41 POPULATION=1000 CASE=recovery METHOD=handbook
make reference
make eda
make evaluate
make measure-monitor
```

- [CLI](../../scripts/replay_lab.py) writes the latest export under ignored `artifacts/tape/`. Preserve a copy before changing inputs. [Reference manifest](../../fixtures/seed41.json) pins the normalized healthy dataset. The separate evaluation files in `artifacts/private/` describe the exercise and fault ledger. Never publish these files or pass them into operational APIs.
- [Analysis](../../intelligence/experiments/eda.py) generates overview PNGs, activity and problem CSVs and summary JSON under `artifacts/analysis/{healthy,recovery,outage}/`. Each output is regenerated from source events.
- [Evaluation](../../intelligence/evaluation/study.py) writes family-level measurements, the validation freeze and private evaluation ledgers to `artifacts/study/`. [Report](../../intelligence/evaluation/report.py) reconstructs the comparison table. The full study and [resource trial](../../scripts/measure_monitor.py) stay outside ordinary CI.
- `make test-db`, `make test`, `make contracts`, `make web-test`, `make browsers` and `make browser` reproduce checks. The browser suite uses one lane. See [monitor tests](../../apps/web/tests/monitor.spec.ts) and [unit tests](../../tests/unit/test_intelligence.py). Stop with `make stop`.

## Exploratory findings

Seed 41, 40 participants, 3 problems, 60 minutes. The healthy source contained 315 attempts, 315 verdicts and 8 complaints. All 638 deliveries passed validation with no gaps or conflicts. The duplicate exercise delivered 22 extra copies (3.33% of 660). The correction added one verdict version. The flood had 680 deliveries and the single-reporter exercise had 668. All twelve isolated exercises passed the source checks with no quarantines or incomplete chains at full arrival.

| Problem | AC | WA | WA share | Reports | Distinct reporters | Reports per attempt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 60 | 40 | 40.00% | 1 | 1 | 0.0100 |
| B | 51 | 46 | 47.42% | 1 | 1 | 0.0103 |
| C | 57 | 61 | 51.69% | 6 | 4 | 0.0508 |

Across the contest, five people sent eight reports (2.54 per 100 attempts). Reporter counts overlap across problems. C attracted 75% of complaints without an injected defect. Report concentration alone is weak evidence.

| Quantity | Mean | Median | Population variance | SD | P95 | IQR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Submissions per two minutes | 10.50 | 10.50 | 18.32 | 4.28 | 18.55 | 6.00 |
| Attempts per participant | 7.88 | 6.50 | 20.11 | 4.48 | 14.20 | 5.25 |
| Prior attempts before first AC, solved pairs | 0.73 | 0 | 1.12 | 1.06 | 2 | 1 |
| Judge service, seconds | 0.92 | 0.74 | 0.33 | 0.57 | 1.89 | 0.63 |
| Queue, seconds | 0.56 | 0.36 | 0.35 | 0.59 | 1.70 | 0.63 |
| Arrival lag, seconds | 0.97 | 0.55 | 15.14 | 3.89 | 2.36 | 0.85 |

The median first acceptance was 1,201.127 seconds among solved participant/problem pairs. Two-minute volume had Pearson correlation −0.190 with reports and +0.360 with visible pending attempts. Thirty related windows offer little basis for causal inference. EDA uses settlement after all revisions, complaint occurrence time and pending counts as known at each close. Empty rates and undefined correlations are missing. Variances are in squared units. In dense seed 41 the peak pending count was 8 in the recovery exercise and 788 under partial outage.

## Evaluation protocol

[ADR 018](../decisions/018-statistical-monitor.md) records the selection. Development used seeds 101–102, validation 201–203 and final testing 301–305. Each seed spans both 40 and 1,000 participants and the same twelve scenarios. All variants stay together, giving 48, 72 and 120 one-hour contests respectively. Each final scenario has five independent seed families and two densities. Combinations are separately exercised by unit tests.

Version 1 thresholds are engineering hypotheses. Compare policies by validation incident F1, selecting core within 0.02 of the best, then using declaration order to break ties. Core combines handbook, latency, pending and duplicates. Triage adds complaints. Fast replaces handbook in triage with rolling. Validation selected **triage** before the first final run. Its 44 TP, 3 FP and 16 FN give 93.62% precision, 73.33% recall and 0.8224 F1. Fast tied. The handbook confirmation constraint was retained. The original freeze binds generator, cleaning, features, detector, grouping, matching and partition code to digest `d79868b129da3cce0924b7ab4ce63c7236f0c09d97509fd9d8012d17208aaebc`. The local freeze is a reproducibility check. A developer with filesystem access can replace it.

Count one detection per alert key at first confirmation. Match chronologically, then by stable key. Only same problem or infrastructure-wide scope is eligible. Observation intervals must intersect the fault and detection must occur between onset and 150 seconds after recovery. Resolve ambiguity by earliest onset then fault ID. Consume each truth once. A repeat compatible alert is a duplicate and a false positive. Unmatched labels are misses. The match identifies a prompt to investigate within scope and time, without requiring a correct causal diagnosis. For single corrections, the injection interval includes the affected submission before the replacement arrives. Ambiguity and report abuse are operational events, not proven judge failures.

## Results

### Review regression

External review reproduced the original evaluation at `844be7e`. The corrected run used all 240 contests and the same thresholds, partitions, matching code and selection rule. These families are a regression benchmark. Fresh independent evidence would require new families. Detector 1.1 selected triage again at validation F1 0.8224. The updated source digest is `5ffb751d643d0e50bd462609819e209280e64fcc50b68689dae08cc1850ec354`.

| Triage on 120 test contests | TP | FP | FN | Precision | Recall | F1 | Median s | P95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reviewed | 71 | 12 | 29 | 0.8554 | 0.7100 | 0.7760 | 150 | 750 |
| Corrected | 71 | 11 | 29 | 0.8659 | 0.7100 | 0.7802 | 150 | 750 |

Only the 40-person outage at seed 304 changed triage counts. Pending work first triggered at 24:30. At 36:30 the pending signal withdrew while a late latency finding showed recovery. At 38:30 the latency finding became confirmed. The old implementation forgot the closed group's membership and counted a second key. The correction revises the existing investigation, removing one duplicate false positive. The same duplicate disappeared for core and fast. Standalone latency gained one false positive (23 to 24) because the corrected scan made the renewed latency confirmation visible on the same outage. Group recovery still had 59 observations with a median of 270 seconds.

### Detector comparison

Validation F1 is shown alongside test measurements. Detection delay runs from onset to first available confirmation, only for matches. P95 uses nearest rank. Recovery is the median delay to the first recorded recovery at or after actual recovery among matched incidents with such an observation. Unobserved recoveries and misses are excluded from delay summaries. Healthy rates use 20 healthy or hard-control hours. Duplicates are fractions of all alert keys. Mean detector time per contest excludes generation and features. Policy cost adds the individual measured detector costs to grouping time. Timings vary by host.

| Detector | Val F1 | TP | FP | FN | Precision | Recall | F1 | Median s | P95 s | Healthy FP/h | Duplicates | Recovered | Recovery s | Mean ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| handbook | 0.2857 | 20 | 0 | 80 | 1.0 | 0.2 | 0.3333 | 270.0 | 270 | 0.0 | 0.0 | 18 | 270.0 | 0.94 |
| static | 0.2973 | 20 | 5 | 80 | 0.8 | 0.2 | 0.32 | 150.0 | 510 | 0.25 | 0.0 | 15 | 270 | 0.86 |
| rolling | 0.3333 | 20 | 0 | 80 | 1.0 | 0.2 | 0.3333 | 150.0 | 150 | 0.0 | 0.0 | 18 | 270.0 | 0.97 |
| z | 0.3288 | 20 | 10 | 80 | 0.6667 | 0.2 | 0.3077 | 150.0 | 150 | 0.05 | 0.0 | 20 | 270.0 | 0.95 |
| mad | 0.2637 | 20 | 21 | 80 | 0.4878 | 0.2 | 0.2837 | 150.0 | 150 | 0.15 | 0.0244 | 19 | 270 | 1.7 |
| ewma | 0.3288 | 20 | 0 | 80 | 1.0 | 0.2 | 0.3333 | 150.0 | 270 | 0.0 | 0.0 | 20 | 270.0 | 0.87 |
| cusum | 0.3333 | 20 | 0 | 80 | 1.0 | 0.2 | 0.3333 | 270.0 | 390 | 0.0 | 0.0 | 20 | 270.0 | 0.88 |
| complaints | 0.4819 | 27 | 11 | 73 | 0.7105 | 0.27 | 0.3913 | 150 | 870 | 0.15 | 0.0 | 14 | 270.0 | 1.75 |
| reporters | 0.2115 | 21 | 62 | 79 | 0.253 | 0.21 | 0.2295 | 150 | 870 | 0.6 | 0.0 | 11 | 270 | 1.86 |
| latency | 0.2439 | 17 | 24 | 83 | 0.4146 | 0.17 | 0.2411 | 150 | 1110 | 0.0 | 0.5854 | 14 | 330.0 | 1.86 |
| pending | 0.2118 | 16 | 22 | 84 | 0.4211 | 0.16 | 0.2319 | 510.0 | 990 | 0.0 | 0.5789 | 0 | — | 0.69 |
| duplicates | 0.1644 | 10 | 12 | 90 | 0.4545 | 0.1 | 0.1639 | 150.0 | 150 | 0.0 | 0.5455 | 10 | 270.0 | 0.67 |
| core | 0.6364 | 50 | 0 | 50 | 1.0 | 0.5 | 0.6667 | 210.0 | 390 | 0.0 | 0.0 | 48 | 270.0 | 4.24 |
| triage | 0.8224 | 71 | 11 | 29 | 0.8659 | 0.71 | 0.7802 | 150 | 750 | 0.15 | 0.0 | 59 | 270 | 6.0 |
| fast | 0.8224 | 71 | 11 | 29 | 0.8659 | 0.71 | 0.7802 | 150 | 750 | 0.15 | 0.0 | 59 | 270 | 6.02 |

### Selected policy by exercise

| Scenario | True positives | False positives | Misses |
| --- | ---: | ---: | ---: |
| healthy | 0 | 1 | 0 |
| hard | 0 | 2 | 0 |
| checker | 5 | 1 | 5 |
| overlap | 5 | 0 | 5 |
| ambiguous | 6 | 2 | 4 |
| slow | 10 | 1 | 0 |
| duplicate | 10 | 1 | 0 |
| flood | 10 | 0 | 0 |
| spam | 10 | 1 | 0 |
| correction | 0 | 1 | 10 |
| outage | 10 | 1 | 0 |
| recovery | 5 | 0 | 5 |

Resampling five whole test families 2,000 times with seed 41 gives a descriptive 95% percentile interval of 0.725 to 0.821 for triage F1. With just five independent families this interval is exploratory.

### Implications

The selected policy detected 26/50 sparse incidents with zero false alerts and 45/50 dense incidents with eleven false alerts. Its complexity improved coverage over the handbook alone by adding independent operational signals. It still missed all ten single corrections. [Preview freshness](../../integrations/simulator/preview.py) independently invalidates a pinned calculation when a source revision changes. A sparse checker change can remain invisible to the WA screen by design. All 15 missed checker, overlap and recovery exercises were sparse. Keep manual complaint intake and direct evidence review available.

The static rule can flag a difficult problem throughout a healthy contest. Median/MAD and smoothed z screens still raised 21 and 10 false positives. Standalone infrastructure screens often issued correlated problem alerts. Grouping reduced repeated signals. Counts can catch spam while distinct-reporter thresholds can miss it. Validation and test performance differ. No estimate here establishes real contest accuracy.

## Resource measurements

These original pre-review measurements describe detector 1.0. The larger 1.1 evidence records need separate capacity measurements. One isolated local trial per size on the Apple Silicon development machine. Seed 41, recovery exercise, one Python process at a time. Seconds except the final two columns. The clock advances 65 real-equivalent seconds at 60× in a single sleep-free call. Quality includes manifest hashing. Persistence includes commit into a fresh schema with indexes. API time is the median of five warm authenticated in-process requests after one warm-up at minute 25. Peak resident memory covers the Python process including this harness. PostgreSQL, OS cache and browser memory are excluded.

| People | Attempts | Events | Generate | Quality | Replay | Aggregate | Features | Detect | Persist | API ms | Peak MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 315 | 638 | 0.00540 | 0.00524 | 0.00011 | 0.00073 | 0.01804 | 0.00482 | 0.01744 | 2.76 | 130.3 |
| 100 | 790 | 1593 | 0.00862 | 0.01295 | 0.00027 | 0.00135 | 0.01808 | 0.00505 | 0.03431 | 2.91 | 131.0 |
| 1000 | 8021 | 16201 | 0.07577 | 0.13418 | 0.00378 | 0.01210 | 0.01845 | 0.00565 | 0.38719 | 5.42 | 136.9 |
| 10000 | 80051 | 161716 | 0.81897 | 1.53962 | 0.06133 | 0.21105 | 0.02236 | 0.00666 | 3.93275 | 30.70 | 201.6 |

At 10,000 participants, EXPLAIN ANALYZE showed a backward index-only scan on observation_arrival for the watermark lookup (0.035 ms) and an index scan on observation_drill for 1,537 C deliveries (1.341 ms). COPY and manifest construction dominate this trial. Longer contests, multiple readers and multiple workers require separate experiments. These observations do not establish production capacity.

## Verification and limits

262 Python cases (181 unit and 81 integration), six frontend component cases and 90 browser journeys passed locally. Browser coverage includes Chromium, Firefox and WebKit with 30 tests per engine and 78 automated axe checks, including the source dialog, historical selection, recovery, mobile and grouped evidence. Keyboard inspection, themes and 390 px reflow were exercised. Manual screen-reader and native Safari checks remain open.

Domain coverage remained 401/401 statements and 84/84 branches. A separate run measured 195/202 statements and 56/64 branches in the simulator, 493/551 and 184/216 in imported intelligence modules, 1243/1263 and 144/156 in the API, 165/210 and 52/72 in the worker, and 272/293 and 74/80 in database Python. This excludes SQL, browser processes and optional offline scripts absent from the Python test run.

Only generated synthetic observations are supported. The dashboard exercise is bounded at 1,000 participants and one current replay per contest. Historical runs remain stored. Production retention, sustained throughput, operator studies, causal diagnosis and real-source calibration remain open. Learning status is unverified.
