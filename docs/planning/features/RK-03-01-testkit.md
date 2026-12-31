---
id: RK-03-01
title: "Test kit for consumers"
epic: RK-03
status: done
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

- [x] A consumer runs the contract tests with one import
- [x] The package contains no protected test cases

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
- 2026-12-31: The contract tests, faults, fake clock and mini datasets were added with [ADR-020](../../adr/ADR-020-testkit.md), which needs the confirmation of the maintainer. The testkit now depends on `bb-research-bench`, and three helpers of that package became public within their modules. The lab of the reference experiment fulfils both contracts. `consumer_contract_smoke` runs a file outside the repository with one import. A test of the wheel proves that it contains only code, and the mini datasets are constructed. All tests passed locally on Windows with Python 3.12 and 3.13 and on Linux with Python 3.12. Twelve defects that were built into copies of the testkit made its tests fail. No CI run exists yet, because nothing was pushed.
- 2026-12-31: The maintainer accepted ADR-020.
