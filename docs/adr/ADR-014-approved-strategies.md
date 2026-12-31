# ADR-014 Approved strategies

Status: accepted

Date: 2026-12-31

## Context

ADR-004 plans the discovery of strategies through entry points with a check against an approved catalogue. The guide names the checked properties, which are distribution, version, name and target. It leaves open whether an unused entry also counts, where the catalogue comes from and which part of the code creates objects.

## Decision

- `ApprovedStrategy` connects a distribution, its exact version and the name of an entry point with a `ComponentSpec`. The `entrypoint` of the component is the expected target.
- `load_strategies` checks every installed entry of the group `bb_research.strategies.v1`. An entry that is not approved stops the run, even if the study does not use it. An approved entry that is not installed only matters if the study selects it.
- An entry point name may appear once in the whole environment. A second copy of the same package counts as a duplicate as well.
- A study passes its components. Each one has to have the same fingerprint as the approved component. The import path of the study is compared and never imported.
- The catalogue is created in the code or the reviewed configuration of a lab. The package offers no reader for it.
- All problems are collected and reported before the first import.
- `load_strategies` returns classes or factories. The composition root of a lab in `bootstrap/` creates the objects. ResearchKit itself has no concrete clients and therefore no `bootstrap/` folder. The tests contain a small lab that shows this use.

## Alternatives

Ignoring unused unknown entries would allow a shared environment for several labs, but the environment of a run would then contain unreviewed plugins. A range of versions would need less maintenance, but a new version could change the results without a review.

## Consequences

Every update of a strategy package needs a change in the catalogue. Labs with different strategies need separate environments.

The check reads the metadata of the installed packages and trusts it. It does not compare the files with the `digest` of the component, and it does not detect a module of the same name that comes earlier in `sys.path`. It is no protection against a manipulated environment, for which the locked installation is responsible. Importing an approved module also runs the code of its parent packages and its dependencies.

## Origin

The choices were made during RK-02-01. The maintainer accepted them on 2026-12-31.
