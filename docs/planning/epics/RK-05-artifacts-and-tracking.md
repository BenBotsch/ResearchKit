---
id: RK-05
title: "Local artifacts and MLflow adapter"
status: planned
priority: p2
depends_on: [RK-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-05 Local artifacts and MLflow adapter

## Goal

Store results safely on a local disk and make external tracking optional.

## Acceptance

The report is identical with MLflow disabled. Checksums are validated.

## Not in scope

No mandatory cloud account and no approval of external access.

## Depends on

- [RK-02](RK-02-offline-runner.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-05-01](../features/RK-05-01-local-store.md) | Local artifact store with atomic publication | [RK-02-06](../features/RK-02-06-cli.md) |
| [RK-05-02](../features/RK-05-02-mlflow-adapter.md) | Optional MLflow adapter | [RK-05-01](../features/RK-05-01-local-store.md) |
| [RK-05-03](../features/RK-05-03-tracing-allowlist.md) | Tracing with a field allowlist | [RK-05-01](../features/RK-05-01-local-store.md) |
| [RK-05-04](../features/RK-05-04-restore-exercise.md) | Restore exercise with a mini study | [RK-05-01](../features/RK-05-01-local-store.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
