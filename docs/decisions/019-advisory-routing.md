# 019 — Advisory complaint routing

**Date** — 2027-01-01

**Status** — Proposed

## Context

The director needs a first reading of incoming complaints while retaining access to the full report and existing incident links.

## Problem

How can a local classifier suggest the reported topic without exercising contest authority?

## Constraints

Keep synthetic evidence separate, preserve manual processing, use existing role checks, durable jobs and audit transactions. Apply [ADR 014](014-ai-evidence.md) and [ADR 016](016-ml-evaluation.md).

## Alternatives considered

Manual review needs no training but offers no suggestions. Rules are inexpensive and miss indirect language. The classical comparison measures accuracy, uncertainty and process cost on the same grouped inputs.

## Decision

Propose the validation-selected word and character logistic model with abstention. Export local JSON and verify integrity. Keep immutable predictions and director actions separate from the receipt. Preserve human routing on reclassification. Keep preview input outside the queue and training data.

## Reasoning

Mixed logistic regression had the highest validation macro F1. The portable adapter avoids loading serialized Python objects in the API and worker. Director confirmation limits the effect of mistaken suggestions.

## Consequences

Only directors see predictions and route reports. The API and worker need consistent local artifacts. Prediction history consumes storage. Activation never rewrites prior outcomes.

## Failure modes

Unfamiliar wording, short inputs, similar technical terms and class drift can yield confident errors. Missing models trigger manual routing. A compromised local filesystem exceeds the integrity guarantee. Inspect errors and roll back when needed.

## Evidence

See the [comparison](../engineering/routing-results.md), [operating limits](../engineering/model-card.md) and [browser journey](../../apps/web/tests/routing.spec.ts). No human-labeled field evaluation has taken place.

## Conditions for reconsideration

Revisit after external review, independent adjudication, population shifts, new access requirements or unacceptable operational burden.
