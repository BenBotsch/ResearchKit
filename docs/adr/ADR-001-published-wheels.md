# ADR-001 Published packages instead of a shared service or checkout

Status: proposed

Date: 2026-12-31

## Context

Five labs need the same contracts and the same statistics. A shared service would have to run for every demo, and a shared checkout would couple the repositories.

## Decision

The labs install versioned wheels from ResearchKit at build time. ResearchKit imports no lab and runs no central service. Released wheels are archived locally and verified by checksum.

## Consequences

A change of a contract reaches a lab only through its lockfile. A separate CI job has to prove that no local workspace import hides a missing wheel.

## Origin

The decision was derived from the guide. The maintainer has not confirmed it yet.
