# 010 — Immutable verdict history and frozen snapshots

**Date** — 2026-12-29

**Status** — Accepted design

## Context

A judge may revise a verdict after a reviewer has opened a case.

## Problem

Which inputs explain an earlier calculation?

## Constraints

Preserve provenance, contest isolation and repeatable comparisons.

## Alternatives considered

Overwriting a current row loses history. A time cutoff alone can include late arrivals during replay.

## Decision

Append ordered verdict revisions. Freeze explicit attempt and revision membership, policy, source scope and epoch. Incomplete inputs block finalization.

## Reasoning

A list of exact versions can reproduce the board even when current observations change.

## Consequences

Store membership and expose freshness separately from historical validity.

## Failure modes

An order conflict or missing attempt could give false certainty. Quarantine conflicts, flag coverage gaps and invalidate pending review on relevant change.

## Evidence

The [late revision scenario](../product/reference-scenario.md#additional-acceptance-scenarios) specifies expected behavior. Storage costs are unknown.

## Conditions for reconsideration

Revisit representation if snapshot size or retention obligations require another reproducible encoding.
