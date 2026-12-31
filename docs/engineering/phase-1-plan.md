# Phase 1 implementation contract

**Approved Phase 1 contract.** The Python implementation and local checks are documented in the [engineering guide](scoring-engine.md) and [performance report](performance.md). The work order below preserves the original acceptance criteria. The goal is a reproducible Python calculation and an inspectable trace witness. Inputs and expected results are defined by the [scoring specification](../product/scoring-specification.md) and [reference scenario](../product/reference-scenario.md).

## Module ownership

| Location | Deliverable |
| --- | --- |
| Repository root | Python project metadata, reproducible dependency resolution and setup instructions |
| `packages/domain/` | Framework-independent value types, snapshot validation, pair scoring, ranking, simulation, differences and pattern witness functions |
| `packages/contracts/` | Input and result shapes at the boundary, with explicit units and revision identity |
| `fixtures/` | Reviewed synthetic examples derived from the Markdown tables |
| `tests/unit/` | Pytest checks for domain rules, failures and invariants |
| `.github/workflows/` | Minimal GitHub Actions verification on pushes and pull requests |

Use only Python standard library facilities in the scoring core. No FastAPI, Pydantic, PostgreSQL, React, Azure, Docker or AI dependencies there. Keep I/O, parsing and test tooling outside the calculation. No database, live judge, participant execution, approval service or web interface in this phase.

## Work order

1. **Set up reproducibly.** Recheck local Python and CI availability, choose a mutually supported interpreter and document creation of a fresh project-local virtual environment. Select minimal compatible development dependencies including Pytest. Record the interpreter constraint, dependency sources and reproducible locked resolution, then verify a clean installation locally and in CI. Choose versions in Phase 1.
2. **Validate and freeze.** Parse scoped IDs, clock units, precise instants and source revision order. Validate known problems and players. Report conflicting duplicates, pending outcomes and missing evidence explicitly. Return immutable normalized inputs with source references. Reject any ambiguity that prevents a final comparison.
3. **Score each board in two passes.** In pass one, use a hash map keyed by participant and problem to retain the earliest AC instant and deterministic witness ID. In pass two count settled non-AC attempts strictly earlier than that instant. Aggregate solved pairs and floor each elapsed solve duration to whole minutes before adding 20 minutes per counted failure. Return per-pair evidence, including charged IDs, so a reviewer can reproduce totals.
4. **Rank.** Sort participants with solves by descending solve count, ascending penalty and stable ID. Return full rows with ordinal ranks. Empty input yields an empty board.
5. **Simulate.** Derive the affected set from frozen scope. Validate exact candidate multiplicity, membership, version bindings and settlement before overlaying outcomes. Reuse the pure scorer for original and proposed boards. Never mutate evidence. Compare by ID over the full union, then derive entrants, departures, indirect moves and top-100 membership. Invalid proposals return diagnostics without final totals.
6. **Explain the witness.** For each clock check whether the window ending there is 101, allowing windows to share a bit. Validate binary input and trace lengths. Return expected pulses, observed values, matched ranges and first divergent clock, or no divergence. Keep the applicable statement version and ambiguity separate from the arithmetic. Generate no replacement verdicts from a trace.
7. **Automate.** Run the same Pytest command locally and through GitHub Actions with read-only repository permissions and no secrets. Report failures with synthetic identifiers and retain reproducible instructions. Confirm the workflow fits the spending constraint before enabling it.

## Complexity and checks

For N normalized attempts and U participants, expected hash lookup is constant time. Each pass and pair aggregation cost O(N), sorting costs O(U log U), and joining board rows costs O(U). Two boards preserve **O(N + U log U)** expected time and O(N + U) space including evidence. This assumes linear revision selection, bounded keys and candidate input proportional to N. Track raw delivery count separately if repeated revisions dominate. No timestamp sort is required.

Use independently hand-calculated expectations for every [acceptance scenario](../product/reference-scenario.md#additional-acceptance-scenarios), both complete boards, all five impact counts and the clock-five witness. Add empty input, invalid clocks, malformed IDs, unsupported verdicts, exact minute boundaries, no trace divergence and proposal immutability. Verify that no invalid candidate can produce an approvable result. Stale-version checks here are pure input checks. Concurrent database enforcement belongs to Phase 3.

Evaluate property-based testing against small exhaustive cases and a simple sorted reference calculation. Candidate properties include permutation invariance, identical outcomes giving zero difference, one solve per pair, and unchanged scores after adding later settled attempts to solved pairs. Preserve counterexamples and seeds. Adopt additional tooling only if coverage justifies the dependency.

## Completion criteria

An engineering reviewer can recreate the environment, run local and CI checks, reproduce the worked boards and witness, trace each penalty to attempts and observe explicit rejection of invalid comparisons. Deliver the domain functions, synthetic examples, tests, CI evidence, usage notes and updated progress. Record unresolved limits and review the work before starting the full-stack phase.
