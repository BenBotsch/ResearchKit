"""Results of a run and their review.

An abstention, a technical failure and a wrong answer are different results. None of them
can be stored in the form of another one, and a missing value is never a zero.
"""

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from bb_contracts.canonical import canonical_json
from bb_contracts.identity import ArtifactId, CaseId, Digest, EvidenceId, Reference, RunId
from bb_contracts.manifests import (
    _NAME,
    _REASON,
    _SOURCE,
    DatasetManifest,
    Sensitivity,
    _typed,
    _unique,
)
from bb_contracts.values import CalendarDay, Quantity, Timestamp, _fields, _require, _text

_MEDIA_TYPE = re.compile(r"(?=.{1,128}$)[a-z0-9][a-z0-9.+-]*/[a-z0-9][a-z0-9.+-]*")
# Every segment starts with a letter, a digit or an underscore, so `..` is impossible.
_PATH = re.compile(r"(?=.{1,1024}$)[A-Za-z0-9_][A-Za-z0-9._-]*(?:/[A-Za-z0-9_][A-Za-z0-9._-]*)*")
_MAX_COUNT = 2**53 - 1  # Larger integers lose precision in many JSON readers.
_STRICTNESS = tuple(Sensitivity)  # Declared from the least to the most confidential class.


class PredictionStatus(StrEnum):
    """Outcome of a case. Whether an answer is correct is decided by a metric."""

    OK = "ok"
    ABSTAIN = "abstain"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Prediction:
    """Outcome of one run for one case.

    Attributes:
        run_id: Run that produced the outcome.
        case_id: Case of the split.
        status: Answer, deliberate abstention or technical failure.
        value_json: Answer as canonical JSON text, only with the status `ok`.
        confidence: Value from 0 to 1 for the answer. It is not a probability by itself.
        evidence_ids: Evidence for the outcome.
        reason_code: Name of the reason, required for an abstention and a failure.
    """

    run_id: RunId
    case_id: CaseId
    status: PredictionStatus
    value_json: str | None = None
    confidence: float | None = None
    evidence_ids: frozenset[EvidenceId] = frozenset()
    reason_code: str | None = None

    def __post_init__(self) -> None:
        _typed(RunId, self.run_id, "run_id")
        _typed(CaseId, self.case_id, "case_id")
        _typed(PredictionStatus, self.status, "status")
        for evidence_id in _typed(frozenset, self.evidence_ids, "evidence_ids"):
            _typed(EvidenceId, evidence_id, "evidence id")
        _check_reason(self.reason_code, needed=self.status is not PredictionStatus.OK)
        if self.status is PredictionStatus.OK:
            text = _typed(str, self.value_json, "value_json")
            value = json.loads(text)
            if value is None or canonical_json(value).decode() != text:
                raise ValueError("an answer needs a value in canonical JSON")
        elif self.value_json is not None or self.confidence is not None:
            raise ValueError(f"the status {self.status} permits neither a value nor a confidence")
        if self.confidence is not None:
            confidence = _number(self.confidence)
            if not 0 <= confidence <= 1:
                raise ValueError(f"the confidence is not between 0 and 1: {confidence}")
            object.__setattr__(self, "confidence", confidence)

    @property
    def value(self) -> object:
        """The answer as a new JSON value, or `None` without an answer."""
        return None if self.value_json is None else json.loads(self.value_json)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed, or if the status
                does not fit the value or the reason.
        """
        run_id, case_id, status, value, confidence, evidence_ids, reason_code = _fields(
            data,
            "run_id",
            "case_id",
            "status",
            "value",
            "confidence",
            "evidence_ids",
            "reason_code",
        )
        return cls(
            run_id=RunId(_text(run_id)),
            case_id=CaseId(_text(case_id)),
            status=PredictionStatus(_text(status)),
            value_json=None if value is None else canonical_json(value).decode(),
            confidence=_optional_number(confidence),
            evidence_ids=_unique(
                evidence_ids, lambda item: EvidenceId(_text(item)), "evidence_ids"
            ),
            reason_code=_optional_text(reason_code),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with sorted evidence."""
        return {
            "run_id": str(self.run_id),
            "case_id": str(self.case_id),
            "status": self.status.value,
            "value": self.value,
            "confidence": self.confidence,
            "evidence_ids": sorted(str(item) for item in self.evidence_ids),
            "reason_code": self.reason_code,
        }


class Relation(StrEnum):
    """Relation of a passage to the statement that cites it."""

    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CONTEXT = "context"


@dataclass(frozen=True, slots=True)
class Evidence:
    """Concrete place in a fixed state of a source.

    Attributes:
        id: Name of the evidence.
        source_snapshot: Digest of the source as it was read.
        locator: Passage, region or time span in one line, such as `page 3, paragraph 2`.
        extracted_at: Time of the extraction.
        valid_from: First day of validity, or `None` if it is unknown or does not apply.
        valid_to: First day after the validity, or `None` for an open end.
        relation: Relation to the statement.
    """

    id: EvidenceId
    source_snapshot: Digest
    locator: str
    extracted_at: Timestamp
    valid_from: CalendarDay | None
    valid_to: CalendarDay | None
    relation: Relation

    def __post_init__(self) -> None:
        _typed(EvidenceId, self.id, "id")
        _typed(Digest, self.source_snapshot, "source_snapshot")
        _require(_REASON, self.locator, "locator")
        _typed(Timestamp, self.extracted_at, "extracted_at")
        for name in ("valid_from", "valid_to"):
            if getattr(self, name) is not None:
                _typed(CalendarDay, getattr(self, name), name)
        if self.valid_from is not None and self.valid_to is not None:
            if self.valid_from.jurisdiction != self.valid_to.jurisdiction:
                raise ValueError("valid_from and valid_to have different jurisdictions")
            if self.valid_from.day >= self.valid_to.day:
                raise ValueError("valid_to is not after valid_from")
        _typed(Relation, self.relation, "relation")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        id_, source_snapshot, locator, extracted_at, valid_from, valid_to, relation = _fields(
            data,
            "id",
            "source_snapshot",
            "locator",
            "extracted_at",
            "valid_from",
            "valid_to",
            "relation",
        )
        return cls(
            id=EvidenceId(_text(id_)),
            source_snapshot=Digest(_text(source_snapshot)),
            locator=_text(locator),
            extracted_at=Timestamp.from_json(extracted_at),
            valid_from=None if valid_from is None else CalendarDay.from_json(valid_from),
            valid_to=None if valid_to is None else CalendarDay.from_json(valid_to),
            relation=Relation(_text(relation)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "id": str(self.id),
            "source_snapshot": str(self.source_snapshot),
            "locator": self.locator,
            "extracted_at": self.extracted_at.to_json(),
            "valid_from": None if self.valid_from is None else self.valid_from.to_json(),
            "valid_to": None if self.valid_to is None else self.valid_to.to_json(),
            "relation": self.relation.value,
        }


class ScoreStatus(StrEnum):
    """State of a metric value.

    `undefined` means that the value has no definition, for example without positive
    cases. `failed` means a technical error.
    """

    OK = "ok"
    UNDEFINED = "undefined"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Interval:
    """Bounds of an estimate and the versioned method behind them."""

    lower: float
    upper: float
    method: Reference

    def __post_init__(self) -> None:
        object.__setattr__(self, "lower", _number(self.lower))
        object.__setattr__(self, "upper", _number(self.upper))
        if self.lower > self.upper:
            raise ValueError("the lower bound is above the upper one")
        _typed(Reference, self.method, "method")


@dataclass(frozen=True, slots=True)
class Score:
    """Value of one metric for one run.

    Attributes:
        run_id: Run that was measured.
        metric_ref: Name and version of the metric.
        stratum: Name of the subset, or `None` for all cases.
        status: Whether the value exists and why it does not.
        n: Number of cases in the denominator, at least 1 with the status `ok`.
        estimate: Value, only with the status `ok`.
        interval: Bounds of the estimate, or `None` if none were computed.
        reason_code: Name of the reason, required for a missing value.
    """

    run_id: RunId
    metric_ref: Reference
    stratum: str | None
    status: ScoreStatus
    n: int
    estimate: float | None = None
    interval: Interval | None = None
    reason_code: str | None = None

    def __post_init__(self) -> None:
        _typed(RunId, self.run_id, "run_id")
        _typed(Reference, self.metric_ref, "metric_ref")
        if self.stratum is not None:
            _require(_NAME, self.stratum, "stratum")
        _typed(ScoreStatus, self.status, "status")
        _count(self.n, "n")
        _check_reason(self.reason_code, needed=self.status is not ScoreStatus.OK)
        if self.status is ScoreStatus.OK:
            if self.n < 1:
                raise ValueError("a value without cases is undefined")
            object.__setattr__(self, "estimate", _number(self.estimate))
            if self.interval is not None:
                _typed(Interval, self.interval, "interval")
        elif self.estimate is not None or self.interval is not None:
            raise ValueError(f"the status {self.status} permits neither an estimate nor bounds")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed, or if the status
                does not fit the estimate or the reason.
        """
        (
            run_id,
            metric_ref,
            stratum,
            status,
            n,
            estimate,
            lower,
            upper,
            method,
            reason_code,
        ) = _fields(
            data,
            "run_id",
            "metric_ref",
            "stratum",
            "status",
            "n",
            "estimate",
            "lower",
            "upper",
            "method",
            "reason_code",
        )
        interval = None
        if (lower, upper, method) != (None, None, None):
            interval = Interval(_number(lower), _number(upper), Reference.parse(_text(method)))
        return cls(
            run_id=RunId(_text(run_id)),
            metric_ref=Reference.parse(_text(metric_ref)),
            stratum=_optional_text(stratum),
            status=ScoreStatus(_text(status)),
            n=_count(n, "n"),
            estimate=_optional_number(estimate),
            interval=interval,
            reason_code=_optional_text(reason_code),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        interval = self.interval
        return {
            "run_id": str(self.run_id),
            "metric_ref": str(self.metric_ref),
            "stratum": self.stratum,
            "status": self.status.value,
            "n": self.n,
            "estimate": self.estimate,
            "lower": None if interval is None else interval.lower,
            "upper": None if interval is None else interval.upper,
            "method": None if interval is None else str(interval.method),
            "reason_code": self.reason_code,
        }


@dataclass(frozen=True, slots=True)
class Artifact:
    """File written by a run.

    Attributes:
        id: Name of the artifact.
        uri: Relative path below the artifact folder, or a source as in `DatasetManifest`.
        media_type: Media type such as `application/json`, without parameters.
        size_bytes: Size of the file.
        digest: Digest of the file.
        access_class: Data class, at least as strict as that of every input.
        retention: Name of the rule that decides how long the file is kept.
    """

    id: ArtifactId
    uri: str
    media_type: str
    size_bytes: int
    digest: Digest
    access_class: Sensitivity
    retention: str

    def __post_init__(self) -> None:
        _typed(ArtifactId, self.id, "id")
        # The text stays out of the message, because it may contain a password.
        if not isinstance(self.uri, str) or not (
            _PATH.fullmatch(self.uri) or _SOURCE.fullmatch(self.uri)
        ):
            raise ValueError("missing or invalid uri")
        _require(_MEDIA_TYPE, self.media_type, "media_type")
        _count(self.size_bytes, "size_bytes")
        _typed(Digest, self.digest, "digest")
        _typed(Sensitivity, self.access_class, "access_class")
        _require(_NAME, self.retention, "retention")

    def check_inputs(self, inputs: Iterable["DatasetManifest | Artifact"]) -> None:
        """Check that the artifact is at least as confidential as its inputs.

        Raises:
            ValueError: If an input has a stricter class or if no input is given.
        """
        needed = inherited_class(inputs)
        if _STRICTNESS.index(self.access_class) < _STRICTNESS.index(needed):
            raise ValueError(f"{self.id} is {self.access_class}, but its inputs are {needed}")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        id_, uri, media_type, size_bytes, digest, access_class, retention = _fields(
            data, "id", "uri", "media_type", "size_bytes", "digest", "access_class", "retention"
        )
        return cls(
            id=ArtifactId(_text(id_)),
            uri=_text(uri),
            media_type=_text(media_type),
            size_bytes=_count(size_bytes, "size_bytes"),
            digest=Digest(_text(digest)),
            access_class=Sensitivity(_text(access_class)),
            retention=_text(retention),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "id": str(self.id),
            "uri": self.uri,
            "media_type": self.media_type,
            "size_bytes": self.size_bytes,
            "digest": str(self.digest),
            "access_class": self.access_class.value,
            "retention": self.retention,
        }


def inherited_class(inputs: Iterable[DatasetManifest | Artifact]) -> Sensitivity:
    """Return the strictest data class of all inputs.

    Raises:
        ValueError: If no input is given, because the class would then be a guess.
    """
    classes = [
        item.access_class if isinstance(item, Artifact) else item.sensitivity for item in inputs
    ]
    if not classes:
        raise ValueError("no input is given, so the data class is unknown")
    return max(classes, key=_STRICTNESS.index)


class Decision(StrEnum):
    """Decision of a review."""

    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class Review:
    """Decision of a person about exactly one content.

    Attributes:
        artifact_digest: Digest of the reviewed file.
        reviewer_role: Role such as `domain-expert`, never the name of a person.
        decision: Approval or rejection.
        rationale: Reason in one line.
        reviewed_at: Time of the decision.
    """

    artifact_digest: Digest
    reviewer_role: str
    decision: Decision
    rationale: str
    reviewed_at: Timestamp

    def __post_init__(self) -> None:
        _typed(Digest, self.artifact_digest, "artifact_digest")
        _require(_NAME, self.reviewer_role, "reviewer_role")
        _typed(Decision, self.decision, "decision")
        _require(_REASON, self.rationale, "rationale")
        _typed(Timestamp, self.reviewed_at, "reviewed_at")

    def approves(self, artifact: Artifact) -> bool:
        """Return whether this review approves the current content of the artifact."""
        return self.decision is Decision.APPROVED and self.artifact_digest == artifact.digest

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        artifact_digest, reviewer_role, decision, rationale, reviewed_at = _fields(
            data, "artifact_digest", "reviewer_role", "decision", "rationale", "reviewed_at"
        )
        return cls(
            artifact_digest=Digest(_text(artifact_digest)),
            reviewer_role=_text(reviewer_role),
            decision=Decision(_text(decision)),
            rationale=_text(rationale),
            reviewed_at=Timestamp.from_json(reviewed_at),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "artifact_digest": str(self.artifact_digest),
            "reviewer_role": self.reviewer_role,
            "decision": self.decision.value,
            "rationale": self.rationale,
            "reviewed_at": self.reviewed_at.to_json(),
        }


def _check_reason(reason_code: object, *, needed: bool) -> None:
    if needed:
        _require(_NAME, reason_code, "reason_code")
    elif reason_code is not None:
        raise ValueError("the status ok permits no reason_code")


def _number(value: object) -> float:
    """Return an exact finite float. `Quantity` already contains this check."""
    return Quantity(value, "1").value  # type: ignore[arg-type]


def _optional_number(value: object) -> float | None:
    return None if value is None else _number(value)


def _optional_text(value: object) -> str | None:
    return None if value is None else _text(value)


def _count(value: object, name: str) -> int:
    if type(value) is not int or not 0 <= value <= _MAX_COUNT:
        raise ValueError(f"missing or invalid {name}: {value!r}")
    return value
