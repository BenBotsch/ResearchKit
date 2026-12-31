# ADR-002 Shared code needs two real users

Status: proposed

Date: 2026-12-31

## Context

Interview, retrieval and calibration look similar in several labs, although their meaning and their error cases may differ.

## Decision

Code moves into ResearchKit when two real users share its meaning and its error cases. Domain rules, thresholds and mandatory questions stay in the lab.

## Consequences

Some code exists twice for a while. The shared packages stay small, and a class with a single user never enters them.

## Origin

The decision was derived from the guide. The maintainer has not confirmed it yet.
