"""Execution of one run on all cases of a partition.

The runner never receives the reference labels of the evaluated cases. Every planned case
gets exactly one prediction, also after a technical failure.
"""

import json
import logging
import os
import random
from collections.abc import Callable, Iterable, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
from typing import Protocol, Self

from bb_contracts import (
    CaseId,
    Digest,
    Environment,
    EvidenceId,
    GroupId,
    Network,
    Prediction,
    PredictionStatus,
    RunId,
    SplitManifest,
    Timestamp,
    canonical_json,
)

from bb_bench.isolation import (
    NetworkBlockedError,
    Role,
    check_unreadable,
    claim_process,
    network_blocked,
    random_state_restored,
)
from bb_bench.runs import RunRecord, RunState

CONFIGURATION_FILE = "configuration.json"
PREDICTIONS_FILE = "predictions.jsonl"

_LOG = logging.getLogger(__name__)
# Libraries such as PyTorch and TensorFlow do not derive their errors from MemoryError.
_MEMORY_ERRORS = {"MemoryError", "OutOfMemoryError", "ResourceExhaustedError"}


class FailureReason(StrEnum):
    """Reason code of a technical failure."""

    OUT_OF_MEMORY = "resource_out_of_memory"
    TIMEOUT = "resource_timeout"
    NETWORK = "network_blocked"
    INVALID_OUTPUT = "invalid_output"
    ERROR = "strategy_error"


@dataclass(frozen=True, slots=True)
class Case:
    """Input of one case without its label.

    Attributes:
        id: Case of the split.
        group: Group of dependent cases.
        input_json: Input as canonical JSON text, so that it cannot refer to other objects.
    """

    id: CaseId
    group: GroupId
    input_json: str

    def __post_init__(self) -> None:
        if canonical_json(json.loads(self.input_json)).decode() != self.input_json:
            raise ValueError("the input is not canonical JSON")

    @classmethod
    def from_record(
        cls, record: dict[str, object], *, id_field: str, group_field: str, inputs: Iterable[str]
    ) -> Self:
        """Take the named input fields from a record and leave everything else out.

        Raises:
            ValueError: If a field is missing or malformed.
        """
        names = list(inputs)
        missing = {id_field, group_field, *names} - record.keys()
        if missing or not names:
            raise ValueError(f"no input fields or missing fields: {sorted(missing)}")
        content = {name: record[name] for name in names}
        return cls(
            CaseId(record[id_field]),  # type: ignore[arg-type]
            GroupId(record[group_field]),  # type: ignore[arg-type]
            canonical_json(content).decode(),
        )

    @property
    def input(self) -> object:
        """The input as a new JSON value."""
        return json.loads(self.input_json)


@dataclass(frozen=True, slots=True)
class Example:
    """Training case with its label. It never belongs to the evaluated partition."""

    case: Case
    label: object


@dataclass(frozen=True, slots=True)
class Answer:
    """Answer of a strategy. The value is JSON and not `None`."""

    value: object
    confidence: float | None = None
    evidence_ids: frozenset[EvidenceId] = frozenset()


@dataclass(frozen=True, slots=True)
class Abstention:
    """Deliberate decision against an answer."""

    reason_code: str
    evidence_ids: frozenset[EvidenceId] = frozenset()


class Strategy(Protocol):
    """Port for the inference."""

    def predict(self, data: object, *, seed: int) -> Answer | Abstention:
        """Answer one case.

        Args:
            data: Input of the case. It contains neither the label nor the group.
            seed: Seed for this case, below 2**32. It does not depend on other cases.
        """
        ...


class Trainable(Strategy, Protocol):
    """Port for strategies that learn from the training cases first."""

    def fit(self, examples: Sequence[Example], *, seed: int) -> None:
        """Learn from cases of other partitions."""
        ...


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
    planned = sorted(cases, key=lambda case: case.id.value)
    examples = sorted(training, key=lambda example: example.case.id.value)
    network = _validate(record, planned, examples, configuration, split, environment)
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
        with (
            random_state_restored(),
            network_blocked() if network is Network.DISABLED else nullcontext(),
        ):
            predictions, failure = _predict_all(record, create, planned, examples)
        content = b"".join(canonical_json(item.to_json()) + b"\n" for item in predictions)
        _write_new(folder / PREDICTIONS_FILE, content)
    except KeyboardInterrupt:
        record.advance(RunState.CANCELLED, clock()).write(folder)
        raise
    record = replace(record, predictions_digest=Digest(sha256(content).hexdigest()))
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


def _predict_all(
    record: RunRecord,
    create: Callable[[], Strategy],
    cases: Sequence[Case],
    examples: Sequence[Example],
) -> tuple[list[Prediction], FailureReason | None]:
    run_id, seed = record.run.id, record.run.seed
    try:
        random.seed(seed)
        strategy = create()
        if examples:
            strategy.fit(examples, seed=seed % 2**32)  # type: ignore[attr-defined]
    except (Exception, SystemExit) as error:
        reason = _reason(error)
        _LOG.warning("%s could not prepare the strategy: %s", run_id, type(error).__name__)
        _LOG.debug("Cause of the failure", exc_info=True)
        return [_failed(run_id, case, reason) for case in cases], reason
    return [_predict(run_id, strategy, case, seed) for case in cases], None


def _predict(run_id: RunId, strategy: Strategy, case: Case, seed: int) -> Prediction:
    case_seed = int.from_bytes(sha256(f"{seed}:{case.id}".encode()).digest()[:4])
    random.seed(case_seed)
    try:
        result = strategy.predict(case.input, seed=case_seed)
    except (Exception, SystemExit) as error:
        # The message may contain text of the case, so only the debug level shows it.
        _LOG.warning("%s failed for %s: %s", run_id, case.id, type(error).__name__)
        _LOG.debug("Cause of the failure", exc_info=True)
        return _failed(run_id, case, _reason(error))
    try:
        if isinstance(result, Abstention):
            return Prediction(
                run_id,
                case.id,
                PredictionStatus.ABSTAIN,
                evidence_ids=result.evidence_ids,
                reason_code=result.reason_code,
            )
        if isinstance(result, Answer):
            return Prediction(
                run_id,
                case.id,
                PredictionStatus.OK,
                canonical_json(result.value).decode(),
                result.confidence,
                result.evidence_ids,
            )
    except (ValueError, TypeError, RecursionError) as error:
        _LOG.warning("%s returned an invalid result: %s", run_id, type(error).__name__)
    return _failed(run_id, case, FailureReason.INVALID_OUTPUT)


def _failed(run_id: RunId, case: Case, reason: FailureReason) -> Prediction:
    return Prediction(run_id, case.id, PredictionStatus.FAILED, reason_code=reason.value)


def _reason(error: BaseException) -> FailureReason:
    """Classify an error by itself or by the first known error that led to it."""
    current: BaseException | None = error
    while current is not None:
        if any(kind.__name__ in _MEMORY_ERRORS for kind in type(current).__mro__):
            return FailureReason.OUT_OF_MEMORY
        if isinstance(current, NetworkBlockedError):
            return FailureReason.NETWORK
        if isinstance(current, TimeoutError):
            return FailureReason.TIMEOUT
        current = current.__cause__ or current.__context__
    return FailureReason.ERROR


def _write_new(path: Path, content: bytes) -> None:
    """Write a file that must not exist yet."""
    with path.open("xb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
