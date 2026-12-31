"""Execution of one run on all cases of a partition.

The runner never receives the reference labels of the evaluated cases. Every planned case
gets exactly one prediction, also after a technical failure.
"""

import json
import os
from collections.abc import Callable, Iterable, Sequence
from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from bb_contracts import (
    Digest,
    Environment,
    Network,
    Prediction,
    PredictionStatus,
    Protocol,
    SplitManifest,
    Timestamp,
    canonical_json,
)

from bb_bench.isolation import (
    Role,
    check_unreadable,
    claim_process,
    network_blocked,
    random_state_restored,
)
from bb_bench.resources import Measurement, Resources, read_values
from bb_bench.runs import RunRecord, RunState
from bb_bench.strategy import (
    Case,
    Example,
    FailureReason,
    Strategy,
    failed_case,
    predict_case,
    prepare,
)
from bb_bench.worker import Job, Limits, Outcome, pack, run_job

CONFIGURATION_FILE = "configuration.json"
PREDICTIONS_FILE = "predictions.jsonl"


def now() -> Timestamp:
    """Return the current time."""
    return Timestamp(datetime.now(UTC))


def execute(  # noqa: PLR0913
    record: RunRecord,
    create: Callable[[], Strategy],
    cases: Iterable[Case],
    *,
    configuration: bytes,
    split: SplitManifest,
    environment: Environment,
    root: Path,
    training: Iterable[Example] = (),
    unreadable: Iterable[Path] = (),
    protocol: Protocol | None = None,
    measurement: Measurement | None = None,
    clock: Callable[[], Timestamp] = now,
) -> RunRecord:
    """Execute a run and store its configuration, its predictions and its record.

    The files are written to a new folder below `root` with the name of the run. The state
    stays `running` until a scorer has read the predictions. If the strategy cannot be created
    or trained, the run fails, and all cases are stored as failed.

    Args:
        record: Draft of the run.
        create: Creates the strategy. It is called while the network is blocked.
        cases: All cases of the evaluated partition. Their order does not matter.
        configuration: Canonical JSON behind the `config_digest` of the run.
        split: Split of the run.
        environment: Software that is running now.
        root: Folder for all runs.
        training: Labelled cases of other partitions. If there are any, the strategy is trained.
        unreadable: Files such as the reference labels. The run only starts if the operating
            system denies this process the access to them.
        protocol: Protocol of the run. With it, the strategy runs in its own process, which is
            stopped when the budget `wall_time` of the run or `case_time` of a case is used
            up. Both are given in seconds, and other limits of the budget are not enforced.
            Without a protocol there is no time limit.
        measurement: Request to store `resources.json`. It needs the protocol.
        clock: Source of the times in the record.

    Returns:
        The record after the last prediction.

    Raises:
        RuntimeError: If this process has already scored a run.
        ValueError: If an input does not match the run or a file of `unreadable` can be read.
            No file was written in this case.
        FileExistsError: If this attempt already has a folder.
        KeyboardInterrupt: If the user stops the run. Its state is `cancelled` then.
    """
    if measurement is not None and protocol is None:
        raise ValueError("a measurement needs the protocol of the run")
    planned = sorted(cases, key=lambda case: case.id.value)
    examples = sorted(training, key=lambda example: example.case.id.value)
    network = _validate(record, planned, examples, configuration, split, environment)
    limits = None if protocol is None else _limits(record, protocol)
    if measurement is not None:
        _check_warmup(record, measurement, split)
    job = Job(
        run_id=record.run.id,
        seed=record.run.seed,
        cases=tuple(planned),
        warmup=() if measurement is None else measurement.warmup,
        offline=network is Network.DISABLED,
        code=b""
        if limits is None
        else pack(create, examples, None if measurement is None else measurement.device),
    )
    model_size = None
    if measurement is not None and measurement.model is not None:
        model_size = _size(measurement.model)
    check_unreadable(unreadable)
    claim_process(Role.STRATEGY)

    folder = root / record.run.id.value
    root.mkdir(parents=True, exist_ok=True)
    folder.mkdir()
    _write_new(folder / CONFIGURATION_FILE, configuration)
    for state in (RunState.VALIDATED, RunState.QUEUED, RunState.RUNNING):
        record = record.advance(state, clock())
        record.write(folder)
    try:
        outcome = None
        if limits is None:
            predictions, failure = _run_here(job, create, examples)
        else:
            outcome = run_job(job, limits)
            predictions, failure = outcome.predictions, outcome.failure
        content = b"".join(canonical_json(item.to_json()) + b"\n" for item in predictions)
        _write_new(folder / PREDICTIONS_FILE, content)
    except KeyboardInterrupt:
        record.advance(RunState.CANCELLED, clock()).write(folder)
        raise
    record = replace(record, predictions_digest=Digest(sha256(content).hexdigest()))
    if measurement is not None and outcome is not None and failure is None:
        _resources(record, measurement, outcome, model_size).write(folder)
    if failure is not None:
        record = record.advance(RunState.FAILED, clock(), reason_code=failure.value)
    record.write(folder)
    return record


def _validate(  # noqa: PLR0913, PLR0917
    record: RunRecord,
    cases: Sequence[Case],
    examples: Sequence[Example],
    configuration: bytes,
    split: SplitManifest,
    environment: Environment,
) -> Network:
    """Compare all inputs with the run and return the permitted network access."""
    run = record.run
    if record.state is not RunState.DRAFT:
        raise ValueError(f"{run.id} is already {record.state}")
    if sha256(configuration).hexdigest() != run.config_digest.value:
        raise ValueError("the configuration does not match the run")
    if split.digest != run.split_ref.digest:
        raise ValueError("the split does not match the run")
    if environment.pin != run.environment_ref:
        raise ValueError("the installed software does not match the run")

    partitions = {partition.name: partition.groups for partition in split.partitions}
    if record.partition not in partitions:
        raise ValueError(f"the split has no partition {record.partition!r}")
    evaluated = partitions.pop(record.partition)
    ids = [case.id for case in (*cases, *(example.case for example in examples))]
    if len(set(ids)) != len(ids):
        raise ValueError("a case appears twice")
    groups = {case.group for case in cases}
    if groups != evaluated:
        difference = sorted(str(group) for group in groups ^ evaluated)
        raise ValueError(f"the cases do not cover exactly the partition: {difference}")
    if {example.case.group for example in examples} - frozenset().union(*partitions.values()):
        raise ValueError("a training case does not belong to another partition")
    return Network(json.loads(configuration)["network"])


def _limits(record: RunRecord, protocol: Protocol) -> Limits:
    pin = record.run.protocol_ref
    if (protocol.ref, protocol.digest) != (pin.ref, pin.digest):
        raise ValueError("the protocol does not match the run")
    return Limits.of(protocol)


def _check_warmup(record: RunRecord, measurement: Measurement, split: SplitManifest) -> None:
    """Keep evaluated groups out of the warm-up, because a cache would answer them faster."""
    other = {
        group
        for partition in split.partitions
        if partition.name != record.partition
        for group in partition.groups
    }
    if {case.group for case in measurement.warmup} - other:
        raise ValueError("a case of the warm-up does not belong to another partition")


def _size(model: Path) -> int:
    """Return the size of a file or of all files in a folder."""
    files = [model] if model.is_file() else [path for path in model.rglob("*") if path.is_file()]
    if not files:
        raise ValueError(f"no file in {model}")
    return sum(path.stat().st_size for path in files)


def _run_here(
    job: Job, create: Callable[[], Strategy], examples: Sequence[Example]
) -> tuple[Sequence[Prediction], FailureReason | None]:
    """Answer all cases in this process."""
    with random_state_restored(), network_blocked() if job.offline else nullcontext():
        strategy = prepare(job.run_id, create, examples, job.seed)
        if isinstance(strategy, FailureReason):
            return [failed_case(job.run_id, case, strategy) for case in job.cases], strategy
        return [predict_case(job.run_id, strategy, case, job.seed) for case in job.cases], None


def _resources(
    record: RunRecord, measurement: Measurement, outcome: Outcome, model_size: int | None
) -> Resources:
    if record.predictions_digest is None:
        raise ValueError("the predictions are not final")
    run = record.run
    statuses = [prediction.status for prediction in outcome.predictions]
    return Resources(
        run_id=run.id,
        predictions_digest=record.predictions_digest,
        protocol_ref=run.protocol_ref,
        split_ref=run.split_ref,
        partition=record.partition,
        environment_ref=run.environment_ref,
        machine=measurement.machine,
        accelerator=measurement.accelerator,
        warmup=tuple(case.id for case in measurement.warmup),
        price=measurement.price,
        statuses={status.value: statuses.count(status) for status in PredictionStatus},
        starts=outcome.starts,
        readings=read_values(
            measurement,
            statuses,
            outcome.starts,
            outcome.uses,
            interrupted=outcome.interrupted,
            peak_ram=outcome.peak_ram,
            peak_vram=outcome.peak_vram,
            model_size=model_size,
        ),
        cases=outcome.uses,
    )


def _write_new(path: Path, content: bytes) -> None:
    """Write a file that must not exist yet."""
    with path.open("xb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
