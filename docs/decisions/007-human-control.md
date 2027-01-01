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

Reserve approval and rejection of eligible private simulations for contest directors under [ADR 013](013-approval.md). Apply the [permissions matrix](../product/requirements.md#permissions-matrix) on every request.

- Participants submit private complaints and read only their own receipts and approved public information. Public visitors see only sanitized synthetic demonstrations.
- Problem setters investigate assigned problems, inspect authorized evidence and propose corrections. Reviewers read authorized evidence, investigation history and decision history. Neither role may decide.
- AI agents retrieve scoped evidence, investigate, summarize and recommend. They may never approve, reject, publish or modify standings.

## Reasoning

The contest director must inspect the evidence and explain the outcome. A proposal or a read-only review cannot substitute for that decision.

## Consequences

Plan for role checks, evidence-linked rationales and audit history. Official action stays outside the initial application.

## Failure modes

A stale suggestion or forged approval could mislead staff. Recheck permissions and evidence versions at decision time and deny automated writes.

## Evidence

The [product vision](../product/vision.md) records the authority boundary. The [operations tests](../../tests/integration/test_ops.py) enforce the director boundary in local synthetic contests.

## Conditions for reconsideration

Review roles and escalation paths when contest policy changes. Any later integration expansion must preserve human authority and the ban on AI result changes.
