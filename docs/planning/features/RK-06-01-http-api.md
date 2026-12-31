---
id: RK-06-01
title: "HTTP API for studies, runs and reviews"
epic: RK-06
status: planned
priority: p2
owner: unassigned
depends_on: [RK-03-04]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-06-01 HTTP API for studies, runs and reviews

Epic [RK-06](../epics/RK-06-api-and-comparison-view.md) API and React comparison view

## Goal

Expose the local use cases over HTTP.

## Scope

- The seven operations listed in `docs/architecture/data-contracts.md`
- Idempotency key per user and content
- Server-sent events with a monotonic sequence number and resume
- Authorisation per object

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A comparison of incompatible protocols returns 409 with the differences
- [ ] A second test identity cannot read another case or artifact
- [ ] No request accepts a free file path

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `conflict_409`
- `foreign_access_denied`
- `idempotent_start`
- `sse_resume`

## Expected artifacts

- `openapi.json`

## Depends on

- [RK-03-04](RK-03-04-release-and-rollback.md) Release process with rollback

## Source

[Chapter 3](../../source/03-data-contracts.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
