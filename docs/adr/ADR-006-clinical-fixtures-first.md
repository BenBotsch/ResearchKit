# ADR-006 Clinical fixtures before the interview engine

Status: proposed

Date: 2026-12-31

## Context

The guide lets RK-04 depend on clinical fixtures and CL-01 depend on RK-04. As epics these two would wait for each other.

## Decision

CL-01-01 creates the fixtures and depends on the contracts only. RK-04-01 depends on CL-01-01, and the simulator in CL-01-02 depends on RK-04-04.

## Consequences

The epic CL-01 starts before RK-04 is finished. Dependencies are therefore binding at feature level, and the epic level is an orientation.

## Origin

The guide leaves this point open, and the decision was added during the extraction. The maintainer has not confirmed it yet.
