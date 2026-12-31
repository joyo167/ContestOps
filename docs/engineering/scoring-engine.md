# Phase 1 scoring engine

ContestOps is operating in implementation-first mode. This page describes the Python code and reproducible checks. The [approved contract](phase-1-plan.md) and [synthetic policy](../product/scoring-specification.md) define the scope. The only inputs exercised here are synthetic.

## Setup

From the repository root, use Python 3.13 and uv (tested with 3.13.7 and uv 0.11.12). Use the same interpreter series locally and in CI. The domain and demonstration need only the standard library. Development tools are installed in the ignored `.venv` from the PyPI resolution and hashes in [uv.lock](../../uv.lock). No global Python packages are required.

```sh
uv sync --python 3.13 --locked --no-python-downloads
uv run --locked python -m scripts.demo
uv run --locked python -m scripts.demo --json
```

If uv is absent, install it into an isolated tool environment. The following alternative uses only the existing interpreter and leaves global installations alone.

```sh
python3.13 -m venv .venv-tools
.venv-tools/bin/python -m pip install uv==0.11.12
export PATH="$PWD/.venv-tools/bin:$PATH"
uv sync --python 3.13 --locked --no-python-downloads
```

The demo reads the [reference fixture](../../fixtures/problem-c.json). Look at Ada's C row. The original first AC is s6 and s4 costs 20 extra minutes. The trial makes s4 the first AC, so both the 20-minute delay and the 20-minute charge disappear. The demo also deliberately omits s7 in a separate request to show why unchanged evidence matters. No participant program runs.

## How a result is built

| Module | Input and output |
| --- | --- |
| [Input adapters](../../packages/contracts/inputs.py) | Convert decoded JSON values to validated records. File access stays in the calling script. |
| [Domain values](../../packages/domain/models.py) | Frozen contest, UTC clock, scoring policy, attempts, source references, revisions, verdicts and diagnostic codes. IDs are exact strings interpreted within a contest. |
| [Snapshot](../../packages/domain/snapshot.py) | Freeze all accepted evidence and index the selected revision of each attempt. |
| [Scoring](../../packages/domain/scoring.py) | Produce per-pair evidence and ranked entries for the complete displayed board. |
| [Simulation](../../packages/domain/simulation.py) | Bind supplied verdicts to one correction scope, compare two boards and report membership and rank differences. |
| [Trace evidence](../../packages/domain/traces.py) | Compare binary traces against overlapping windows and search for a short distinguishing input. |

### Normalize and freeze

Use integer microseconds throughout. The [fixture format](../../fixtures/README.md) rejects missing units, ambiguous absolute timestamps and unsupported precision before scoring. Source completion time has no role in solve order. The Phase 1 adapter accepts AC, WA and PENDING. Adding another settled verdict requires an explicit mapping.

Synthetic revision numbers start at 1 and are contiguous per attempt. Collapse exact replays. A duplicate revision with different verdict or source is a conflict. Compare the count of unique positive revisions to the largest revision number to detect gaps without materializing a range. Preserve earlier pending history when a later authoritative revision settles it. A pending latest revision anywhere, even after a solve, prevents finalization.

The snapshot copies membership into private dictionaries exposed through read-only views. Nested records are frozen and history is a frozenset. The snapshot ID is a SHA-256 fingerprint of canonical JSON containing the format version, contest, normalized start, policy, epoch, registries, attempts and complete revision history in stable ID order. It identifies content without proving authenticity or freshness. The caller must supply the complete input and advance the epoch on relevant changes.

A failed freeze or trial raises `ValidationError` with sorted, distinct diagnostics and no final board or impact. Keep original source deliveries outside the failed calculation for investigation. The core cannot detect omissions absent from both the input membership and the source history it receives.

### Two passes and full-board impact

1. Retain the minimum (elapsed microseconds, attempt ID) for each accepted pair. Keep unsolved pairs with zero penalty. On ties the ID selects the evidence pointer only.
2. Charge every earlier attempt for a solved pair. All are settled failures because the first pass found the earliest AC. Equal-time attempts cannot contribute. Store charged references and the first AC. Floor each solve separately and add the per-failure penalty.
3. Aggregate, omit zero-solve participants and sort by descending solves, ascending minutes and UTF-8 ID bytes. Ranks are consecutive from one.
4. Derive a whole problem's affected set from the snapshot. Check each candidate before calculating any board, including duplicates, unchanged outcomes, source and revision binding, current proposal version and snapshot identity. The caller supplies the expected scope independently of the batch. Use a local verdict overlay, then discard it. Trial evidence references identify the **original** revisions. Resolve their replacement values through the simulation's frozen candidates and proposal version.
5. Compare the union of both displayed boards before slicing the top K (default 100). Differences follow original rank order, then trial entrants. Movement is original rank minus trial rank, positive upward. An absent entry has no rank and movement is null. For penalty change (trial minus original) an absent participant contributes zero. Entrants and departures count as changed scores but never as numerical rank changes.

Direct participants have a changed verdict even if their score stays fixed. Indirect participants have a changed retained rank without a changed verdict. Unchanged participants have identical displayed rows and no changed verdict. Affected attempts include unchanged candidates. The demo reports all four C attempts, two verdict changes, two changed scores, two rank changes and five versus four solved pairs.

### Trace interpretation

Clocks and window endpoints are one-based and inclusive. Advance one input position after a match to preserve overlaps. An unspecified overlap policy always requires clarification. The expected trace then represents one interpretation and cannot establish fault. The bounded witness search visits binary strings by increasing length and lexicographic order, comparing overlap and reset behavior. It stops at the first difference or the search bound (default 10, maximum 16 clocks). Exhaustive search grows exponentially. The witness never supplies verdicts.

## Cost and integration limits

For N normalized attempts and U participants, scoring and ranking take expected **O(N + U log U)** time and **O(N + U)** space with bounded IDs and average constant-time hash lookup. Comparing two boards adds a linear join. Candidate processing is linear in the submitted rows for valid batches, whose size is at most N.

Freezing is separate. Grouping deliveries and selecting revisions are linear on average in deliveries. Creating a reproducible fingerprint sorts records by identity, costing O(M log M) time and O(M) extra space for M unique registries' entries, attempts and revisions. Diagnostic ordering also costs O(D log D) for D distinct issues. No scorer sorts attempt timestamps.

Future adapters can pass normalized records into `Snapshot`, `score` and `simulate`. A caller can use `Simulation.check_current` against a newer snapshot and current proposal version. It is a pure comparison. It provides no authentication, locking or approval. Persistence, external judge reconciliation and transactional director decisions remain future work. There is no RTL Judge parity claim.

## Reproduce the checks

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked coverage run -m pytest -q
uv run --locked coverage report
uv run --locked python -m pytest -q --hypothesis-show-statistics
uv run --locked python -m scripts.performance
```

The [unit suite](../../tests/unit/) covers input and evidence validation, worked standings, all 15 incomplete subsets of the four-result trial, duplicate and foreign rows, late revisions, entrants, departures, indirect moves, top-100 crossing and trace ambiguity. Stale approval checks stop at domain version comparisons.

The independent chronological oracle sorts each small pair's attempts, then counts strictly earlier failures. Tests compare standings, witness IDs, charged references and penalties across 1,885 exhaustive cases (0–3 attempts, 12 choices each) and 300 randomized contests with seed 20261230. Hypothesis adds shrinking and generated permutations, timestamp boundaries and repeated attempts. Two deterministic properties exercise 120 and 80 passing examples respectively.

The local run passed 97 tests. Domain coverage was 401/401 executable lines and 84/84 branches. The scope excludes adapters and scripts from the domain percentage. The [CI workflow](../../.github/workflows/domain.yml) checks pull requests into main and pushes to main to avoid duplicate branch runs. It enforces at least 95% combined and line coverage. See the [performance observations](performance.md) for the separate timing protocol.
