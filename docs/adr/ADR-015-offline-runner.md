# ADR-015 Offline runner

Status: accepted

Date: 2026-12-31

## Context

The guide asks for a deterministic runner without network access, a separate port for training and checked states from draft to published. It does not define the reason codes of technical failures, the content of `run.json` or the way in which the network is disabled. The feature also asks for a fit port without labels, although a supervised method cannot learn without them.

## Decision

- `execute` runs one `RunSpec` on all cases of one partition. The cases have to cover exactly the groups of the partition. The digests of the configuration, the split and the environment have to match the run, otherwise nothing is written.
- `predict` receives only the input of a case and a seed. The input is copied through JSON, so it cannot refer to a label. `Case.from_record` takes named input fields and leaves out all others.
- `fit` receives the labels of its training cases, because it needs them. These cases have to belong to another partition of the same split. The runner has no parameter for the labels of the evaluated cases.
- The seed of a case is derived from the seed of the run and the case ID. The order of the cases therefore does not change it. The runner sets the generator of `random`. A strategy that uses another generator has to set it with the given seed.
- Every case gets one prediction. Known failures are `resource_out_of_memory`, `resource_timeout`, `network_blocked`, `invalid_output` and `strategy_error`. If the strategy cannot be created or trained, the run fails and all its cases are stored as failed.
- The network is blocked through an audit hook of Python, also for local addresses. Only a study with `network: enabled` permits it.
- Each attempt has its own folder with `configuration.json`, `predictions.jsonl` and `run.json`. An existing folder is never reused. `RunRecord.retry` creates the draft of the next attempt with the same fingerprint and the ID of the previous one.
- `run.json` contains the run, the partition, the history of states and the digest of the predictions. A finished run stays in the state `running` until the scorer of RK-02-03 has read it.
- `current_environment` and `digest_files` describe the installed software and the files of a component, so that a lab does not enter them by hand.

## Alternatives

A separate process for each run would give a stronger isolation and a hard time limit. It follows with the scorer in RK-02-03, because both need the same boundary. A state between `running` and `scored` would show the end of the predictions more clearly, but the guide defines the states. A block of the `socket` class would miss code that has already imported it.

## Consequences

The runner and the strategy share a process. The block of the network does not cover native libraries with their own sockets or child processes, and a strategy could still read a file with labels. Untrusted methods need a container without a network and without these files. On Windows, `asyncio` cannot start an event loop while the network is blocked, because it uses a local connection.

The runner does not stop a strategy that takes too long. It only records a `TimeoutError` that the strategy raises. A process that crashes leaves the state `running` without a digest of the predictions. Someone has to set such a run to `failed` before it can be repeated.

The log names the class of an error and never its message, because the message may contain text of a case. The debug level shows the whole error.

The runner cannot check whether the created strategy is the component that the run names, and it does not compare the cases with the digest of the dataset. Both remain the task of the composition root.

## Origin

The choices were made during RK-02-02 and accepted by the maintainer on 2026-12-31.
