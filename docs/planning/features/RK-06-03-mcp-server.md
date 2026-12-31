---
id: RK-06-03
title: "Read-only MCP server"
epic: RK-06
status: planned
priority: p2
owner: unassigned
depends_on: [RK-06-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-06-03 Read-only MCP server

Epic [RK-06](../epics/RK-06-api-and-comparison-view.md) API and React comparison view

## Goal

Give agents access to protocols and results without execution rights.

## Scope

- Tools `list_protocols`, `get_run_summary` and `compare_runs`

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] No tool accepts shell commands, queries or server URLs
- [ ] Results respect the access class of the artifact

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `tool_surface`
- `access_class_respected`

## Expected artifacts

- `packages/integrations/`

## Depends on

- [RK-06-01](RK-06-01-http-api.md) HTTP API for studies, runs and reviews

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
