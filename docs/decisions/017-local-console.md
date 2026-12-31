# 017 — Synthetic console and private trial storage

**Date** — 2026-12-31

**Status** — Accepted design

## Context

Phase 2 connects the reviewed Phase 1 engine to a local organizer console.

## Problem

A trial must reproduce a hypothetical board without overwriting original judgments or letting the client supply unofficial scores.

## Constraints

Keep the engine independent. Use synthetic data, a small native PostgreSQL cluster and loopback servers. Stay within ₹0 personal expenditure.

## Alternatives considered

Client-side recalculation duplicates ranking logic. Live judge replay requires authorization and revision guarantees. Purely transient previews cannot provide a reloadable comparison.

## Decision

Store normalized immutable evidence, ordered raw candidate lines and a versioned private result projection per valid proposal. Compute with Python outside transactions. Serialize import and final result persistence per contest and recheck freshness before saving. Generate client types from OpenAPI. Keep SQL scoring independent for verification.

## Reasoning

An immutable proposal version supplies a repeatable operation identity. Saving the projection keeps exact row and impact evidence readable across requests. Raw line ordinals allow the duplicate scenario to reach validation.

## Consequences

Cumulative imports keep the registry fixed. Each stored projection costs space proportional to scored pairs. No role or decision rights are implied by local console access.

## Failure modes

Reject conflicting imports, stale snapshots and incomplete batches. Treat different output on replay as a conflict. A failed database read must leave the previous view visibly stale.

## Evidence

See [schema and query plans](../architecture/phase-2-schema.md), [local checks](../engineering/phase-2.md) and [integration tests](../../tests/integration/).

During the review of `490ec3d`, [migration 002](../../database/migrations/002_bind_evidence.sql) tightened proposal binding. The console checks returned snapshot identity before caching evidence or trial responses and refuses unavailable proposal IDs. The [RTL comparison](../../integrations/rtl-judge/compatibility.md) identifies a worker scoring conflict and missing event history. Only an explicit offline synthetic supplement can exercise this comparison.

### Phase 2 clarification on custom scenarios

The [custom endpoint](../architecture/phase-2-api.md#custom-hypothetical-input) is a private arithmetic exercise. A tab retains named inputs and the server recomputes comparisons on demand. This keeps exploratory edits out of the evidence ledger. For these hypotheses alone, expand sparse overrides into complete inputs against the same frozen revisions. Never infer omitted correction evidence. Keep the predefined path, complete-candidate checks and persisted projections intact. No custom scenario qualifies for approval or publication.

## Conditions for reconsideration

Revisit projection storage, mutable registries, contention and isolation before operational ingestion. [ADR 013](013-approval.md) still governs future decisions.
