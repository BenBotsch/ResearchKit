# ADR-004 Versioned JSON Schema contracts and an approved strategy catalogue

Status: accepted

Date: 2026-12-31

## Context

Results are comparable only when both runs use the same meaning of case, metric and status. Plugins discovered by name could also load unknown code.

## Decision

Contracts are exported as JSON Schema with explicit versions. Strategies are discovered through entry points and checked against an approved catalogue before the import.

## Consequences

An unknown version, an unknown entry or a duplicate stops the run. A corrected metric gets a new MetricSpec version, and older values are marked as superseded.

## Origin

The decision was derived from the guide. The maintainer accepted it on 2026-12-31.
