# 008 — Azure deployment strategy

**Date** — 2026-12-29

**Status** — Proposed, conditional

## Context

Future delivery exercises may benefit from a hosted environment if student credits are available.

## Problem

When would an Azure exercise provide enough evidence to justify its operational risk?

## Constraints

₹0 personal spend, no paid service activation and no provisioning or billing changes in Phase 0A. Future cloud work requires explicit authorization.

## Alternatives considered

Local delivery rehearsals avoid cloud exposure. A persistent hosted stack introduces idle costs and maintenance. A temporary exercise could narrow the scope.

## Decision

Keep delivery local for now. Consider a temporary Azure for Students exercise only after verifying eligibility, resource limits, teardown and zero personal cost.

## Reasoning

A specific validation goal and a cleanup plan would make it possible to assess whether hosting adds value.

## Consequences

No cloud topology or managed database is selected. Future plans must address access, privacy, recovery and cleanup ownership.

## Failure modes

Expired credits, retained storage or unexpected traffic could create cost exposure. Skip provisioning if zero personal expenditure cannot be ensured.

## Evidence

The [roadmap](../engineering/roadmap.md) places hosting assessment in Phase 11. Credit availability and service costs have not been checked.

## Conditions for reconsideration

Revisit for a defined hosting need with authorization and verified cost limits. Remain local if conditions are unmet.
