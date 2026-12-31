---
id: RK-02-05
title: "Resource and latency protocol"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-02-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-05 Resource and latency protocol

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Report what a result costs under a fixed measuring procedure.

## Scope

- Cold start separate from warm runs, fixed warm-up, batch size and parallelism
- GPU synchronised before time is taken
- p50, p95, throughput, peak RAM and VRAM, tokens, model size and cost per successful case
- Decorator that measures without changing model code

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] Measurements name the machine class and are not compared across classes
- [x] A run without a GPU reports VRAM as not applicable and not as zero

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `warmup_excluded`
- `vram_not_applicable`

## Expected artifacts

- `resources.json`

## Depends on

- [RK-02-02](RK-02-02-deterministic-runner.md) Deterministic offline runner

## Source

[Chapter 4](../../source/04-benchmarks.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The measurement, the separate process and the time limits were added with [ADR-018](../../adr/ADR-018-resource-protocol.md), which needs the confirmation of the maintainer. The port for a GPU was tested only with a constructed device, because the package has no GPU library.
- 2026-12-31: The maintainer accepted ADR-018.
