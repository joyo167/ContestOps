# 001 — Monorepo organization

**Date** — 2026-12-29

**Status** — Accepted constraint

## Context

The application, worker, contracts, intelligence experiments and documentation will evolve together.

## Problem

How should contributors review related changes across these areas?

## Constraints

Use the Phase 0A directory structure, preserve small public examples and exclude private and generated data.

## Alternatives considered

Separate repositories allow independent access policies but complicate coordinated changes. A single undivided source tree would hide ownership.

## Decision

Keep one repository with explicit module directories. Deployment boundaries remain open.

## Reasoning

A rule change, its tests and its documentation can be reviewed in the same commit.

## Consequences

Contributors must keep imports intentional and limit future checks to relevant work where practical.

## Failure modes

Accidental coupling or large artifacts could slow review. Inspect dependencies and staged file sizes before merging.

## Evidence

The [repository map](../../README.md) reflects the required layout. Build and review costs have not been measured.

## Conditions for reconsideration

Revisit with explicit approval if access restrictions, ownership or measured checkout costs require isolation.
