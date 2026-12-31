---
id: RK-06
title: "API and React comparison view"
status: planned
priority: p2
depends_on: [RK-03]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-06 API and React comparison view

## Goal

Show study results so that invalid comparisons cannot be presented as a win.

## Acceptance

Runs that cannot be compared cannot appear as a winner comparison.

## Not in scope

No complete user interface for the five labs.

## Depends on

- [RK-03](RK-03-consumer-matrix.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-06-01](../features/RK-06-01-http-api.md) | HTTP API for studies, runs and reviews | [RK-03-04](../features/RK-03-04-release-and-rollback.md) |
| [RK-06-02](../features/RK-06-02-comparison-view.md) | Study list and A/B comparison | [RK-06-01](../features/RK-06-01-http-api.md) |
| [RK-06-03](../features/RK-06-03-mcp-server.md) | Read-only MCP server | [RK-06-01](../features/RK-06-01-http-api.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
