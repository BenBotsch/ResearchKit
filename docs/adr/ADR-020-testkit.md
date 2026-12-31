# ADR-020 Testkit for consumers

Status: proposed

Date: 2026-12-31

## Context

Labs connect their strategies and data to ResearchKit through the ports of `bb-research-bench`. The testkit has to check such a connection with one import, inject faults and contain no protected test cases. Until now it was allowed to depend on `bb-research-contracts` only.

## Decision

- The testkit also depends on `bb-research-bench`, because the ports `Strategy` and `Lab` belong to that package. Neither of the other packages imports the testkit.
- A contract is a base class that a consumer inherits. It uses no test framework and raises `AssertionError`, so it works with pytest and `unittest`.
- `StrategyContract` runs a strategy with the same functions as the runner. The same seed has to lead to exactly the same results in every order.
- `LabContract` checks a lab together with one study. It reads the labels in the process of the tests.
- Messages contain numbers, IDs and reason codes. They never contain inputs or labels.
- Faults are injected through a wrapper around the factory of a strategy, so the runner itself has no switch for tests.
- Mini datasets are constructed in the source code. The wheel contains no data files.

## Alternatives

Copies of the ports within the testkit would keep the old boundary, but they could differ from the real ones. A pytest plugin would need no subclass, but it would bind every lab to pytest and act without being visible in the test file. Real excerpts of benchmarks would be more realistic, but they would bring licences and possibly protected cases into the package.

## Consequences

A change of the ports can require a new version of the testkit. Its version range for `bb-research-bench` therefore ends before the next minor version.

`LabContract` is not suitable for a protected holdout. A strategy whose hardware does not calculate deterministically fails the exact comparison of `StrategyContract`. No tolerance is offered, because a stored run could not be repeated exactly either.

The check of the factory only covers whether it can be named by its module. It does not notice a module that the other process cannot find. The network is blocked as described in ADR-015, which is no sandbox.

`Fault.HANG` ends after 60 seconds, so a missing time limit delays a test but does not stop it forever.

## Origin

The choices were made during RK-03-01. They need the confirmation of the maintainer.
