# 005 — Database-backed background processing

**Date** — 2026-12-29

**Status** — Accepted design

Phase 0J accepted the initial direction proposed in Phase 0A.

## Context

Imports and analysis may run beyond a request and must survive worker interruption.

## Problem

How should the application hand work to a separate process and track completion?

## Constraints

Prevent duplicate effects, bound retries and keep local dependencies small.

## Alternatives considered

In-process tasks can disappear on exit. A separate broker such as Redis adds a service and requires coordination with database commits.

## Decision

Use [PostgreSQL-backed jobs](../architecture/background-processing.md) with transactional enqueueing, short claims, expiring leases and idempotent effects.

## Reasoning

Recording pending work alongside the triggering change could reduce gaps between saving state and scheduling a job.

## Consequences

Assume repeated delivery is possible. Define retry limits, inspection of failed jobs and retention of completed work.

## Failure modes

A crash after work but before acknowledgement may cause replay. Test crash recovery, stale claims, queue starvation and contention with review writes.

## Evidence

The [reliability requirements](../product/requirements.md) describe the intended behavior. The [worker suite](../../tests/integration/test_recovery.py) verifies lease and replay behavior. Sustained throughput and lock contention remain unmeasured.

## Conditions for reconsideration

Evaluate Redis, RabbitMQ or Apache Kafka only if measured backlog, contention, routing or replay needs exceed the database approach. Compare recovery semantics and local overhead before selection.
