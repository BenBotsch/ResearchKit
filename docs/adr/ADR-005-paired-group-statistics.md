# ADR-005 Paired comparison of independent groups

Status: proposed

Date: 2026-12-31

## Context

Variants of one case, visits of one patient or frames of one video are not independent. Counting them separately makes intervals too narrow.

## Decision

The split separates groups and never single rows. The comparison resamples the same groups for baseline and candidate and blocks when pairs are missing.

## Consequences

The number of groups is reported next to the number of cases. Small pilots cannot support a claim about effectiveness.

## Origin

The decision was derived from the guide. The maintainer has not confirmed it yet.
