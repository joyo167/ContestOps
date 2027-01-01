# 013 — Transactional human approval and audit history

**Date** — 2026-12-29

**Status** — Accepted design

## Context

Evidence can change while two contest directors inspect the same private simulation.

## Problem

How can one durable disposition survive races, retries and notification failure?

## Constraints

Only contest directors with current membership and permission in the target contest may approve or reject eligible private simulations under [ADR 007](007-human-control.md).

## Alternatives considered

Independent audit writes can be lost. Long locks across human review would block imports.

## Decision

Under ordered, short-lived locks verify membership, permissions and the scoped request key. For either new decision require a rationale, current epoch and versions, complete evidence and exact candidate coverage. Enforce one terminal decision per simulation version.

Commit the simulation state transition, active private simulator state reference update when applicable, human decision, audit entry, idempotency receipt and transactional outbox entry in [one database transaction](../architecture/database-design.md#atomic-decision-transaction). Approval activates that version. Rejection preserves the current active reference. Roll back all writes together on failure.

## Reasoning

Only committed decisions can trigger notifications. Concurrent requests cannot both win.

## Consequences

Use fresh versions for renewed reviews and reconcile uncertain writes by key. No official change follows approval.

## Failure modes

Stale evidence, duplicate approval and failed dispatch require conflict handling and independent outbox retries.

## Evidence

The [review sequence](../architecture/data-flow.md#score-simulation-and-human-approval) identifies race points. The [Phase 3 transaction](../architecture/operations.md#simulation-and-decision) and [concurrency tests](../../tests/integration/test_ops.py) cover conflicts, revocation, stale input, response replay and rollback.

## Conditions for reconsideration

Revisit decision cardinality for a future multi-director policy and lock granularity for measured contention.
