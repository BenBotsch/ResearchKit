"""Ports of a strategy and the conversion of its answers into predictions."""

import json
import logging
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from typing import Protocol, Self

from bb_contracts import (
    CaseId,
    EvidenceId,
    GroupId,
    Prediction,
    PredictionStatus,
    RunId,
    canonical_json,
)

from bb_bench.isolation import NetworkBlockedError

_LOG = logging.getLogger(__name__)
# Libraries such as PyTorch and TensorFlow do not derive their errors from MemoryError.
_MEMORY_ERRORS = {"MemoryError", "OutOfMemoryError", "ResourceExhaustedError"}


class FailureReason(StrEnum):
    """Reason code of a technical failure."""

    OUT_OF_MEMORY = "resource_out_of_memory"
    TIMEOUT = "resource_timeout"
    NETWORK = "network_blocked"
    INVALID_OUTPUT = "invalid_output"
    CRASH = "strategy_crashed"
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
class Usage:
    """Tokens that a model processed for one case."""

    input_tokens: int
    output_tokens: int

    def __post_init__(self) -> None:
        for count in (self.input_tokens, self.output_tokens):
            if type(count) is not int or count < 0:
                raise ValueError(f"not a number of tokens: {count!r}")


@dataclass(frozen=True, slots=True)
class Answer:
    """Answer of a strategy. The value is JSON and not `None`.

    A measured run reports `usage`, which does not appear in the prediction.
    """

    value: object
    confidence: float | None = None
    evidence_ids: frozenset[EvidenceId] = frozenset()
    usage: Usage | None = None


@dataclass(frozen=True, slots=True)
class Abstention:
    """Deliberate decision against an answer."""

    reason_code: str
    evidence_ids: frozenset[EvidenceId] = frozenset()
    usage: Usage | None = None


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


def prepare(
    run_id: RunId, create: Callable[[], Strategy], examples: Sequence[Example], seed: int
) -> Strategy | FailureReason:
    """Create the strategy and train it if there are examples."""
    try:
        random.seed(seed)
        strategy = create()
        if examples:
            strategy.fit(examples, seed=seed % 2**32)  # type: ignore[attr-defined]
    except (Exception, SystemExit) as error:
        return preparation_failed(run_id, error)
    return strategy


def preparation_failed(run_id: RunId, error: BaseException) -> FailureReason:
    """Log the error without its message and return the reason."""
    _LOG.warning("%s could not prepare the strategy: %s", run_id, type(error).__name__)
    _LOG.debug("Cause of the failure", exc_info=True)
    return reason_of(error)


def predict_case(run_id: RunId, strategy: Strategy, case: Case, seed: int) -> Prediction:
    """Answer one case. An error of the strategy leads to a failed prediction."""
    case_seed = int.from_bytes(sha256(f"{seed}:{case.id}".encode()).digest()[:4])
    random.seed(case_seed)
    try:
        result = strategy.predict(case.input, seed=case_seed)
    except (Exception, SystemExit) as error:
        # The message may contain text of the case, so only the debug level shows it.
        _LOG.warning("%s failed for %s: %s", run_id, case.id, type(error).__name__)
        _LOG.debug("Cause of the failure", exc_info=True)
        return failed_case(run_id, case, reason_of(error))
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
    return failed_case(run_id, case, FailureReason.INVALID_OUTPUT)


def failed_case(run_id: RunId, case: Case, reason: FailureReason) -> Prediction:
    """Return the prediction of a case without an answer."""
    return Prediction(run_id, case.id, PredictionStatus.FAILED, reason_code=reason.value)


def reason_of(error: BaseException) -> FailureReason:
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
