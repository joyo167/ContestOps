# 018 — Statistical monitoring and evaluation isolation

**Date** — 2027-01-01

**Status** — Accepted design

## Context

Phase 4 adds synthetic contest observation alongside an approved scoring and decision workflow.

## Problem

How should an organizer notice changes without receiving hidden answers or granting a detector authority over standings?

## Constraints

Use the existing durable worker, PostgreSQL, contest permissions and local resource budget. Preserve learning and review boundaries.

## Alternatives considered

A fixed WA threshold can flag persistent difficulty. A pooled WA comparison misses infrastructure trouble. Adding complaint counts improves coverage but raises false positives. Per-delivery rebuilds increase repeated computation.

## Decision

Trial the validation-selected triage policy. Prepare a deterministic synthetic stream and versioned as-of windows under a worker lease. Expose time-bounded evidence to reviewers and directors. Only a director can create or link an investigation. Keep evaluation truth outside the application.

Following external review of `844be7e`, separate recovery eligibility from published state. Retain every contributor and its trigger, transition and correction observations at each revision. Preserve group identity through withdrawal and reopening. Bind source reads to the chosen revision and window. The existing JSON representation supports this change without a schema migration. External engineering review accepted the corrections at `603270d` for local synthetic use. Independent families, sustained load and real-source validation remain open.

## Reasoning

Five-window pooling, sample floors and confirmation reduce sensitivity to sparse change. Supplement with queue, backlog, duplicate and report screens. Choose using held-out contest families with a frozen protocol.

## Consequences

Quick stepping requires future rows in trusted storage and strict filtering at read time. Retaining versions and older runs consumes disk. Revisit storage before sustained use.

## Failure modes

Late revisions can withdraw an apparent signal. Low volume can hide meaningful changes. A report surge may come from one person. Dropping the time predicate, training on future history or giving future agents raw database access would violate isolation.

## Evidence

The [study](../engineering/phase-4.md#results) originally reported 71 matches, 12 false positives and 29 misses for triage. The [regression run](../engineering/phase-4.md#review-regression) retained all matches and misses with 11 false positives after resolving one duplicate investigation. [Design](../architecture/monitor.md) and [boundary tests](../../tests/unit/test_intelligence.py) detail constraints.

## Conditions for reconsideration

Reassess on new independent populations, changed verdict categories, sustained contention or additional access roles. Any model training or real-source evaluation requires separate authorization.
