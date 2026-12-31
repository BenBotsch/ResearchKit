---
id: RK-01-02
title: "Identifiers, time values and canonical digests"
epic: RK-01
status: in_progress
priority: p0
owner: unassigned
depends_on: [RK-01-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-02 Identifiers, time values and canonical digests

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Give every record a stable identity and a reproducible content fingerprint.

## Scope

- Typed identifiers and `name@version` references
- Canonical JSON with sorted keys, UTF-8 and no NaN, hashed with SHA-256
- UTC timestamps in RFC 3339 and calendar days with a jurisdiction for legal data
- Physical values with a unit, money in minor units or as decimal

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] Equal content yields equal digests on Windows and Linux
- [ ] NaN and infinity are rejected
- [ ] A naive timestamp and a value without a unit are rejected

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `digest_is_order_independent`
- `rejects_nan`
- `rejects_naive_timestamp`
- `rejects_missing_unit`

## Expected artifacts

- `packages/contracts/src/bb_contracts/`

## Depends on

- [RK-01-01](RK-01-01-workspace-scaffold.md) uv workspace with the first three packages

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
