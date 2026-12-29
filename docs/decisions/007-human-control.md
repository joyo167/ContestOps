# 007 — Human-controlled contest decisions

**Date** — 2026-12-29

**Status** — Accepted constraint

## Context

Contest decisions affect standings and participant trust. Automated analyses may be wrong or incomplete.

## Problem

Who can authorize a sensitive disposition or a change to official results?

## Constraints

The first judge integration is read-only. AI must never modify official contest results.

## Alternatives considered

Automated corrections violate the authority boundary. Informal approvals without a case record make review difficult.

## Decision

Reserve sensitive decisions for authorized humans. Initial approvals apply only to the private simulator under [ADR 013](013-approval.md). Keep recommendations and simulations separate from decisions and official results.

## Reasoning

A reviewer needs to inspect source versions, uncertainty and competing explanations before taking responsibility.

## Consequences

Plan for role checks, evidence-linked rationales and audit history. Official action stays outside the initial application.

## Failure modes

A stale suggestion or forged approval could mislead staff. Recheck permissions and evidence versions at decision time and deny automated writes.

## Evidence

The [product vision](../product/vision.md) records the authority boundary. Enforcement awaits implementation and tests.

## Conditions for reconsideration

Review roles and escalation paths when contest policy changes. Any later integration expansion must preserve human authority and the ban on AI result changes.
