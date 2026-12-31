# ADR-009 Reuse across the portfolio

Status: accepted

Date: 2026-12-31

## Context

A read-only survey on 2026-12-31 found the Wilson interval four times in the existing repositories, in SurfaceDefectInspection, MLOpsTemplate, PredictiveMaintenanceMLOps and VoiceDesk. The copies differ in their quantile and in their treatment of zero cases. GraphRAGLab and RemoteSensingVQA both compute a paired difference with a bootstrap interval. FigureKit shows that a published package works, because six repositories already install it.

## Decision

- Code becomes a package when two repositories mean the same by it, as [ADR-002](ADR-002-extraction-rule.md) requires. Similar names are not enough.
- Agent rules, hooks and project scaffolds come from AgenticEngineeringTemplate, UniversalProjectTemplate and MLOpsTemplate. A repository takes over a change through a pull request, and nothing is overwritten automatically.
- Findings are collected in the [findings register](../research/findings.md), including negative and unresolved ones. Each entry links to its evidence at a fixed commit.
- The Wilson interval and the paired comparison of groups are the first shared functions. They move from RK-02-04 into RK-02-07, because they need neither the runner nor the scorer.
- VoiceDesk is the first consumer. Its numbers are compared before and after the change.

## Alternatives

Copying the best version into each repository needs no release, but the copies drift apart again. One repository for all projects would remove versions altogether, but it would couple projects with different dependencies and life cycles.

## Consequences

A first release of `bb-research-contracts` and `bb-research-bench` comes before the consumer matrix of RK-03. It carries a version below 1.0 and promises no stability beyond its minor line. Each publication still needs its own approval.

The bootstrap of MLOpsTemplate resamples within classes and computes other metrics, so it stays where it is. The access to Ollama also stays separate, because the interfaces and error cases of the four repositories differ.

## Origin

The rules were proposed after the survey. The maintainer chose them on 2026-12-31.
