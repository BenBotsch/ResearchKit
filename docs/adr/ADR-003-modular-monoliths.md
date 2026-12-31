# ADR-003 Modular monoliths with ports and adapters

Status: proposed

Date: 2026-12-31

## Context

Local experiments run in one process. Services would add operation without a benefit for the first question of each lab.

## Decision

Each lab is a modular monolith with domain, application, ports, adapters and bootstrap. Separate workers need a reason such as GPU load, fragile decoders or special data rights.

## Consequences

The domain imports no vendor SDK. MediaForensicsLab isolates its decoder from the start because it reads untrusted files.

## Origin

The decision was derived from the guide. The maintainer has not confirmed it yet.
