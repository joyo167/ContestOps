# 013 — Transactional human approval and audit history

**Date** — 2026-12-29

**Status** — Accepted design

## Context

Evidence can change while two reviewers inspect the same private simulation.

## Problem

How can one durable disposition survive races, retries and notification failure?

## Constraints

Only authorized humans may approve current, supported and complete private outcomes under [ADR 007](007-human-control.md).

## Alternatives considered

Independent audit writes can be lost. Long locks across human review would block imports.

## Decision

In a short transaction check permissions, epoch, evidence and coverage under ordered locks. Commit a unique terminal decision per simulation version with rationale, receipt, audit and outbox.

## Reasoning

Only committed decisions can trigger notifications. Concurrent requests cannot both win.

## Consequences

Use fresh versions for renewed reviews and reconcile uncertain writes by key. No official change follows approval.

## Failure modes

Stale evidence, duplicate approval and failed dispatch require conflict handling and independent outbox retries.

## Evidence

The [review sequence](../architecture/data-flow.md#score-simulation-and-human-approval) identifies race points. Concurrency tests are pending.

## Conditions for reconsideration

Revisit decision cardinality for multi-reviewer policy and lock granularity for measured contention.
