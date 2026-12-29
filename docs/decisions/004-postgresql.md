# 004 — PostgreSQL as primary database

**Date** — 2026-12-29

**Status** — Proposed

## Context

An investigation joins submissions, changing verdicts, complaints, evidence versions and human decisions.

## Problem

Where should authoritative application history and review state live?

## Constraints

Preserve relationships and allow concurrent worker and reviewer access on a local system.

## Alternatives considered

SQLite would simplify local setup but needs contention evaluation for concurrent writers. A document store would shift relationship checks into application logic.

## Decision

Evaluate local PostgreSQL for relational records and transactional review history. Defer pgvector and managed databases.

## Reasoning

Relational constraints could protect cross-record references, and a transaction could pair a review with its audit event.

## Consequences

The project would need migration discipline, backup and restore checks and a local database process.

## Failure modes

Overwritten observations, slow joins and unrecoverable backups could undermine investigations. Verify version retention, inspect query plans and rehearse restores.

## Evidence

Requirements F1, F4 and R4 in the [draft](../product/requirements.md) motivate evaluation. Only client availability has been checked.

## Conditions for reconsideration

Reassess after measuring representative writes, retrieval quality, resource use and operational burden.
