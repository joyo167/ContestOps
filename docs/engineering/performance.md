# Phase 1 local performance observations

Measured on 2026-12-30 using a MacBook Air M2, 8 GB unified memory, macOS 27.0 arm64, CPython 3.13.7. These measurements cover in-memory synthetic domain functions. The [application capacity plan](capacity-plan.md) remains untested.

## Protocol

From the repository root run `uv run --locked python -m scripts.performance` after [setup](scoring-engine.md#setup). The [script](../../scripts/performance.py) uses seed 1729, six problems, eight attempts per participant, a two-hour submission window and one settled revision per attempt. It supplies trial results for all C attempts. No dataset is written.

Each size uses three sequential trials with the same frozen input and a garbage collection before each trial. Wall times use a monotonic performance counter. Score covers pair calculation, rank covers aggregation and sorting. Simulation independently validates the complete candidate batch, computes both boards and produces full differences. It includes scoring and ranking again. Do not add the three columns to estimate a single trial's simulation time.

## Observations

Values in each timing column are trial 1 / 2 / 3 in milliseconds.

| Participants | Attempts | Candidates | Score (ms) | Rank (ms) | Simulation (ms) | Peak traced MiB |
| ---: | ---: | ---: | --- | --- | --- | ---: |
| 100 | 800 | 159 | 0.429 / 0.430 / 0.423 | 0.099 / 0.094 / 0.092 | 1.455 / 1.356 / 1.356 | 0.88 |
| 1,000 | 8,000 | 1,353 | 4.698 / 4.645 / 4.685 | 1.055 / 0.934 / 0.940 | 15.075 / 14.923 / 14.565 | 7.69 |
| 10,000 | 80,000 | 13,256 | 59.955 / 60.530 / 59.626 | 11.407 / 11.303 / 11.030 | 250.461 / 240.967 / 233.881 | 76.45 |

At the largest size the median full private simulation took 240.967 ms. The timing trials exclude generation, freezing, fingerprinting and file access. To separate instrumentation costs, one additional run per size measured peak Python allocations with `tracemalloc` across generation, snapshot creation and simulation. This excludes untraced native allocations, interpreter startup and other processes. It is not process RSS or total system memory.

Timing will vary with system load, hash seed, allocator reuse, power and temperature. Three trials on one machine cannot establish tail latency, concurrent capacity, HTTP throughput or database performance. No API, persistence, network, model or worker was involved.
