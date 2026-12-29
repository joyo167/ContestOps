# 006 — Local LLM inference

**Date** — 2026-12-29

**Status** — Accepted design

Phase 0J accepted the initial direction proposed in Phase 0A.

## Context

Reviewers may benefit from a summary of scattered evidence and relevant policy.

## Problem

Can an optional language model provide useful, verifiable assistance within local limits?

## Constraints

No paid APIs, no autonomous decisions, limited memory and no dependency on inference for manual work.

## Alternatives considered

Manual search and deterministic summaries provide baselines. Hosted inference would require separate privacy and cost review.

## Decision

Accept evaluation of local open-weight inference with scoped retrieval and versioned citations. Compare quantized candidates under the [investigation budgets](../architecture/ai-architecture.md). Ollama is experimental. Model, runtime and compression choices remain open.

## Reasoning

Local experiments can measure usefulness and resource costs on the target device before making an operational commitment.

## Consequences

Track model provenance, usage rights, prompt versions, resource usage and unsupported claims. Preserve the evidence-only path.

## Failure modes

A model may invent a citation, follow malicious text or exhaust memory. Validate references, constrain tools and stop optional work when necessary.

## Evidence

The [AI requirements](../product/requirements.md) define candidate checks. No model has been selected or benchmarked.

## Conditions for reconsideration

Defer inference if it harms the review workflow, fails grounding checks or offers little benefit over retrieval alone.
