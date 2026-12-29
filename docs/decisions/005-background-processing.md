# 005 — Database-backed background processing

**Date** — 2026-12-29

**Status** — Proposed

## Context

Imports and analysis may run beyond a request and must survive worker interruption.

## Problem

How should the application hand work to a separate process and track completion?

## Constraints

Prevent duplicate effects, bound retries and keep local dependencies small.

## Alternatives considered

In-process tasks can disappear on exit. A separate broker such as Redis adds a service and requires coordination with database commits.

## Decision

Start by evaluating database-backed jobs with transactional enqueueing, short claims, expiring leases and idempotent effects.

## Reasoning

Recording pending work alongside the triggering change could reduce gaps between saving state and scheduling a job.

## Consequences

Assume repeated delivery is possible. Define retry limits, inspection of failed jobs and retention of completed work.

## Failure modes

A crash after work but before acknowledgement may cause replay. Test crash recovery, stale claims, queue starvation and contention with review writes.

## Evidence

The [reliability requirements](../product/requirements.md) describe the intended behavior. Throughput and lock contention are unknown.

## Conditions for reconsideration

Evaluate a dedicated broker if measured backlog, contention or routing needs exceed the database approach.
