# 016 — ML evaluation and reproducibility

**Date** — 2026-12-29

**Status** — Accepted design

## Context

Related reports and synthetic variants can make a random split overstate generalization.

## Problem

Which comparisons justify changing a model or investigation workflow?

## Constraints

Keep private data and model artifacts out of Git. Compare within local resource limits.

## Alternatives considered

Random row splits risk leakage. Accuracy alone hides rare classes. A manual workflow offers a useful control.

## Decision

Group related examples, hold out contest families and version datasets, splits, models and run settings. Compare on shared inputs against simple and deterministic baselines.

## Reasoning

Consistent examples expose gains from the method and preserve comparable failure cases.

## Consequences

Use the [evaluation plan](../architecture/ai-architecture.md#evaluation-and-operations) for classification, clusters, retrieval, evidence support, abstention and resource cost. MLflow is optional.

## Failure modes

Tuning on held-out families, changing labels or leaking test answers invalidates comparison. Rebuild contaminated splits and report limitations.

## Evidence

The [AI requirements](../product/requirements.md#ai-specific-requirements) define goals. The [synthetic detection study](../engineering/phase-4.md#evaluation-protocol) measures statistical screens only. The [Phase 5 evaluation](../engineering/routing-results.md) compares classical methods and records the frozen [family split](../engineering/dataset-card.md).

## Conditions for reconsideration

Revisit splits, metrics and tooling when real data permissions, distribution shifts or reproducibility costs justify a change.
