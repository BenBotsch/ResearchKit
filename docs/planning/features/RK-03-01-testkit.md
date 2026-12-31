---
id: RK-03-01
title: "Test kit for consumers"
epic: RK-03
status: in_progress
priority: p1
owner: unassigned
depends_on: [RK-02-06]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-03-01 Test kit for consumers

Epic [RK-03](../epics/RK-03-consumer-matrix.md) Wheels and consumer matrix

## Goal

Give labs the shared fakes and contract tests.

## Scope

- Fake clock and mini datasets
- Fault injection for timeout, damaged artifact and wrong version
- Contract tests that a consumer runs against its own adapters

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A consumer runs the contract tests with one import
- [ ] The package contains no protected test cases

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `consumer_contract_smoke`
- `fault_injection`

## Expected artifacts

- `packages/testkit/`

## Depends on

- [RK-02-06](RK-02-06-cli.md) Command line for validate, run and compare

## Source

[Chapter 2](../../source/02-researchkit.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
