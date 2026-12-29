# 002 — Local-first development

**Date** — 2026-12-29

**Status** — Accepted constraint

## Context

The initial development target is an 8 GB Apple Silicon laptop.

## Problem

How can organizers and developers validate the core workflow without a hosted dependency?

## Constraints

Personal spend is capped at ₹0. Paid services and paid AI APIs are excluded.

## Alternatives considered

A cloud-only environment would depend on account access and credits. Mandatory local orchestration could consume resources needed by the application.

## Decision

Keep core development and synthetic validation local. Make inference and future hosted environments optional.

## Reasoning

Small repeatable inputs let contributors isolate errors without sending participant data to an external service.

## Consequences

Document prerequisites, memory requirements and any differences between local and hosted behavior.

## Failure modes

Memory pressure or architecture-specific dependencies could prevent startup. Reduce workload size, disable optional components and record compatibility gaps.

## Evidence

The [environment inventory](../engineering/environment.md) confirms hardware and tools. Runtime capacity remains untested.

## Conditions for reconsideration

Reassess individual workloads if measurements exceed local capacity. Changing the spending boundary requires an explicit project decision.
