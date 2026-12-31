---
id: RK-06-02
title: "Study list and A/B comparison"
epic: RK-06
status: planned
priority: p2
owner: unassigned
depends_on: [RK-06-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-06-02 Study list and A/B comparison

Epic [RK-06](../epics/RK-06-api-and-comparison-view.md) API and React comparison view

## Goal

Present data version, population, primary metric, interval and failures before anything else.

## Scope

- React, TypeScript and Vite with a client generated from OpenAPI
- Study list, comparison, single error and data rights view
- Costs and resources in a second area, single examples after that
- Keyboard operation, text alternatives and patterns in addition to colours

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] Incomparable runs show their differences and no winner
- [ ] All views are usable with the keyboard
- [ ] Data, model, policy and infrastructure errors are distinguishable

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `no_winner_for_incomparable`
- `keyboard_navigation`
- `error_classes`

## Expected artifacts

- `@benbotsch/research-ui`

## Depends on

- [RK-06-01](RK-06-01-http-api.md) HTTP API for studies, runs and reviews

## Source

[Chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
