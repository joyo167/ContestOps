# 009 — Containerization and Kubernetes evaluation

**Date** — 2026-12-29

**Status** — Accepted design

## Context

The API, worker and database may need reproducible packaging and recovery exercises.

## Problem

Which deployment tools are useful for local repeatability, and what would orchestration add?

## Constraints

The development machine has limited memory. Production adoption of Kubernetes remains open. No services or clusters are started in Phase 0.

## Alternatives considered

Native processes minimize overhead. Docker Compose can coordinate local containers. Kubernetes provides additional scheduling and rollout controls at greater operating complexity.

## Decision

Phase 0J accepts the Phase 0A packaging proposal. Use Docker and Docker Compose for [local packaging](../architecture/deployment.md) in Phase 10A. Evaluate Kubernetes separately as a learning and engineering experiment in Phase 10B.

## Reasoning

Comparing the same workload across setups would reveal whether orchestration improves recovery enough to justify its costs.

## Consequences

Document image architecture, resource limits, startup behavior, cleanup and a simpler fallback.

## Failure modes

Memory exhaustion, incompatible images or misleading readiness probes could invalidate a comparison. Record failures and repeat under documented conditions.

## Evidence

The [environment inventory](../engineering/environment.md) verifies client tools only. No container or cluster behavior has been measured.

## Conditions for reconsideration

Consider production Kubernetes only with demonstrated workload needs, operational capacity and an acceptable cost profile.
