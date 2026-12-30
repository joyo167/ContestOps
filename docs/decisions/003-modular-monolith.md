# 003 — Modular monolith architecture

**Date** — 2026-12-29

**Status** — Accepted design

Phase 0J accepted the initial direction proposed in Phase 0A.

## Context

Scoring, incident handling and review share rules while imports and inference may take longer than an interactive request.

## Problem

How should code ownership and execution be separated early in development?

## Constraints

Keep the system understandable on one laptop and preserve review availability during background work.

## Alternatives considered

A single request process risks blocking interactive work. Microservices add network contracts, deployment overhead and distributed failure cases.

## Decision

Use separate Python FastAPI and worker processes sharing application use cases and domain rules. Inject infrastructure adapters behind domain-oriented boundaries.

## Reasoning

The worker can process long jobs independently while the application keeps transaction boundaries and domain behavior explicit.

## Consequences

The two processes must agree on contract versions and coordinate database changes.

## Failure modes

Shared tables may become an implicit interface. Test module contracts and inspect worker contention during review requests.

## Evidence

The [component design](../architecture/component-design.md) identifies shared rules. No load tests establish a need for service extraction.

## Conditions for reconsideration

Reconsider microservices only if measured isolation, scaling or ownership requirements justify distributed operations.
