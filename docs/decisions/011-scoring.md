# 011 — Deterministic scoring and simulation boundaries

**Date** — 2026-12-29

**Status** — Accepted design

## Context

A proposed correction can affect players outside the original complaint.

## Problem

How can staff calculate impact before ML or a live integration?

## Constraints

No participant execution, external publication or inference dependency. Require complete affected coverage.

## Alternatives considered

A top-only patch misses indirect moves. Re-execution requires a trusted judge and lies outside this system.

## Decision

Apply the [synthetic policy](../product/scoring-specification.md) to two full boards from one frozen snapshot. Substitute only validated supplied outcomes and compare the union of displayed participants.

## Reasoning

Reusing one pure calculation isolates the consequence of the proposed verdict changes.

## Consequences

An overlapping-pattern witness explains a disagreement but cannot supply replacement verdicts. Statistical anomaly detection comes later.

## Failure modes

Minute truncation before comparison changes penalties. Missing unchanged candidates hide incomplete scope. Block invalid trials and check full-precision boundaries.

## Evidence

[Hand calculations](../product/reference-scenario.md#hand-calculation) give two changed ranks. The [Phase 1 suite](../../tests/unit/test_scoring.py) compares two-pass results to an independent chronological oracle. [Simulation tests](../../tests/unit/test_simulation.py) cover stale references, full-board movement and exact coverage. [Timing observations](../engineering/performance.md) are local only. RTL Judge parity remains unverified.

## Conditions for reconsideration

Version the policy if independent source and deployment review or an approved contest format requires other rules.
