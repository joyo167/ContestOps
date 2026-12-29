# 015 — Observability and graceful degradation

**Date** — 2026-12-29

**Status** — Accepted design

## Context

A quiet contest, a stalled import and an unavailable model can look alike.

## Problem

How can operators distinguish source silence from internal failure?

## Constraints

Protect private data and reserve resources for interactive work.

## Alternatives considered

A single health flag hides partial failures. Raw payload logging exposes sensitive material.

## Decision

Instrument structured redacted logs, metrics and correlated traces across processes. Track model behavior separately. Propagate deadlines and isolate optional work.

## Reasoning

Freshness, queue age and inference state identify which parts of an investigation remain usable.

## Consequences

Define operational objectives, alert thresholds and restoration exercises before deployment. Prometheus and Grafana remain conditional.

## Failure modes

High-cardinality telemetry or cascading retries could worsen overload. Bound labels, retry budgets and concurrency.

## Evidence

The [failure matrix](../architecture/reliability-security.md#failure-handling-matrix) defines future exercises. The [capacity protocol](../engineering/capacity-plan.md#proposed-measurement-protocol) separates API latency, database contention, queue age, memory pressure and inference across reader counts, ingestion modes and AI profiles. No application measurements exist.

## Conditions for reconsideration

Revise instrumentation and budgets after failure drills, workload trials or new privacy requirements.
