# 014 — AI evidence verification and tool authorization

**Date** — 2026-12-29

**Status** — Accepted design

## Context

Complaint text and rule documents may contain misleading claims or embedded instructions.

## Problem

How can reviewers inspect suggestions without delegating authority?

## Constraints

Enforce scoped access outside the model. Preserve manual review and contest director authority. An AI agent may retrieve authorized evidence, investigate, summarize and recommend. It may never approve, reject, publish or modify standings.

## Alternatives considered

Free-form answers obscure sources. Unrestricted tools allow actions beyond reviewer intent. Manual inspection remains the fallback.

## Decision

Require structured evidence-backed recommendations, validate versions and support, filter retrieval by permission and enforce a bounded [tool allowlist](../architecture/ai-architecture.md#tool-policy).

## Reasoning

An independent gateway can reject unauthorized requests even when generation is misleading.

## Consequences

Preserve run provenance and return uncertainty or abstention for missing or conflicting evidence.

## Failure modes

Fabricated citations, privilege changes and indirect instructions require reference checks, access revalidation and denied tool calls.

## Evidence

The [ambiguous trace](../product/reference-scenario.md#trace-evidence) motivates abstention. Tool safety and citation quality are untested.

## Conditions for reconsideration

Change permissions only after threat review and evidence of need. Disable suggestions if support or containment is inadequate.
