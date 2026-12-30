# Synthetic scoring fixtures

[Problem C](problem-c.json) is the complete [seven-attempt investigation](../docs/product/reference-scenario.md). [Boundary examples](boundaries.json) cover strict ordering, equal timestamps, pending evidence and precision rejection. All identifiers and traces are synthetic.

| Collection | Positional columns |
| --- | --- |
| snapshot.attempts | contest, attempt ID, participant, problem, submission time, unit |
| snapshot.revisions | contest, attempt ID, positive revision number, source ID, verdict |
| batch.results | attempt ID, original revision number, original source ID, proposed verdict |

A snapshot declares a contest ID, epoch, unique participant and problem registries and an absolute start. Use integer ticks or decimal strings with up to six fractional digits for `min`, `s`, `ms` or `us`. Values must resolve exactly to integer microseconds. Use `absolute` with a timestamp such as `2026-01-01T05:30:00.000001+05:30`. The timestamp requires seconds and an explicit offset or Z. JSON floating-point times are rejected.

The batch repeats contest, problem, snapshot ID and proposal version. The demo builds the expected scope independently from the snapshot and top-level problem and proposal version. If editing a synthetic case, regenerate the snapshot ID with `parse_snapshot(data["snapshot"]).id` and deliberately rebind the reviewed batch. Never use an incoming batch to choose its own expected version. Unchanged results are required too.

Run `python3.13 -m scripts.demo --json` from the repository root. The script also constructs an incomplete batch and evaluates the trace under both explicit and ambiguous statement versions.
