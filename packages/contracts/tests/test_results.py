import dataclasses
import pickle
from typing import Any

import pytest
from bb_contracts import (
    Artifact,
    DatasetManifest,
    Digest,
    Evidence,
    Prediction,
    Review,
    Score,
    Sensitivity,
    inherited_class,
)

ANSWER: dict[str, Any] = {
    "run_id": "run-1",
    "case_id": "case-1",
    "status": "ok",
    "value": {"version": "v2", "days": [1, 2.5]},
    "confidence": 0.5,
    "evidence_ids": ["a", "b"],
    "reason_code": None,
}
NO_ANSWER: dict[str, Any] = {**ANSWER, "value": None, "confidence": None}
EVIDENCE: dict[str, Any] = {
    "id": "a",
    "source_snapshot": "0" * 64,
    "locator": "page 3, paragraph 2",
    "extracted_at": "2024-01-01T00:00:00Z",
    "valid_from": {"day": "2022-01-01", "jurisdiction": "DE"},
    "valid_to": {"day": "2024-01-01", "jurisdiction": "DE"},
    "relation": "supports",
}
SCORE: dict[str, Any] = {
    "run_id": "run-1",
    "metric_ref": "ndcg10@1",
    "stratum": None,
    "status": "ok",
    "n": 4,
    "estimate": 0.0,
    "lower": 0.0,
    "upper": 0.5,
    "method": "wilson@1",
    "reason_code": None,
}
NO_SCORE: dict[str, Any] = {
    **SCORE,
    "estimate": None,
    "lower": None,
    "upper": None,
    "method": None,
    "reason_code": "no-positive-cases",
}
ARTIFACT: dict[str, Any] = {
    "id": "report",
    "uri": "reports/run-1.json",
    "media_type": "application/json",
    "size_bytes": 12,
    "digest": "1" * 64,
    "access_class": "restricted",
    "retention": "keep-with-study",
}
REVIEW: dict[str, Any] = {
    "artifact_digest": "1" * 64,
    "reviewer_role": "domain-expert",
    "decision": "approved",
    "rationale": "The numbers match the rows.",
    "reviewed_at": "2024-01-02T00:00:00Z",
}


@pytest.mark.parametrize(
    ("kind", "data"),
    [
        (Prediction, ANSWER),
        (Prediction, {**NO_ANSWER, "status": "abstain", "reason_code": "missing-date"}),
        (Evidence, EVIDENCE),
        (Score, SCORE),
        (Score, {**NO_SCORE, "status": "undefined"}),
        (Artifact, ARTIFACT),
        (Review, REVIEW),
    ],
)
def test_round_trip(kind: Any, data: dict[str, Any]) -> None:
    record = kind.from_json(data)
    assert record.to_json() == data
    assert pickle.loads(pickle.dumps(record)) == record
    assert hash(kind.from_json(data)) == hash(record)
    with pytest.raises(ValueError, match="exactly the fields"):
        kind.from_json({**data, "note": ""})


@pytest.mark.parametrize("status", ["abstain", "failed"])
def test_abstain_requires_reason(status: str) -> None:
    with pytest.raises(ValueError, match="reason_code"):
        Prediction.from_json({**NO_ANSWER, "status": status})
    Prediction.from_json({**NO_ANSWER, "status": status, "reason_code": "timeout"})
    for changes in ({"value": "v1"}, {"value": False}, {"confidence": 0.0}):
        with pytest.raises(ValueError, match="neither a value nor a confidence"):
            Prediction.from_json(
                {**NO_ANSWER, "status": status, "reason_code": "timeout", **changes}
            )


@pytest.mark.parametrize("value", [False, 0, "", [], {}])
def test_empty_answers_are_answers(value: object) -> None:
    assert Prediction.from_json({**ANSWER, "value": value}).to_json()["value"] == value


@pytest.mark.parametrize(
    "changes",
    [
        {"value": None},
        {"value": float("nan")},
        {"reason_code": "timeout"},
        {"confidence": 1.01},
        {"confidence": True},
        {"evidence_ids": ["a", "a"]},
    ],
)
def test_invalid_answer(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Prediction.from_json({**ANSWER, **changes})


def test_answer_cannot_be_changed_from_outside() -> None:
    prediction = Prediction.from_json(ANSWER)
    value: Any = prediction.value
    value["version"] = "v1"
    assert prediction.to_json() == ANSWER


@pytest.mark.parametrize("text", ['{"b":1,"a":2}', "[1, 2]", "null", "{"])
def test_answer_needs_canonical_json(text: str) -> None:
    with pytest.raises(ValueError):
        dataclasses.replace(Prediction.from_json(ANSWER), value_json=text)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"valid_to": EVIDENCE["valid_from"]}, "not after valid_from"),
        ({"valid_to": {"day": "2024-01-01", "jurisdiction": "AT"}}, "different jurisdictions"),
        ({"locator": ""}, "locator"),
        ({"relation": "proves"}, "Relation"),
    ],
)
def test_invalid_evidence(changes: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        Evidence.from_json({**EVIDENCE, **changes})


@pytest.mark.parametrize("status", ["undefined", "failed"])
def test_undefined_has_null_estimate(status: str) -> None:
    score = Score.from_json({**NO_SCORE, "status": status})
    assert score.estimate is None
    assert score.to_json()["status"] == status
    with pytest.raises(ValueError, match="neither an estimate nor bounds"):
        Score.from_json({**NO_SCORE, "status": status, "estimate": 0})
    with pytest.raises(ValueError, match="reason_code"):
        Score.from_json({**NO_SCORE, "status": status, "reason_code": None})


@pytest.mark.parametrize(
    "changes",
    [
        {"n": 0},
        {"estimate": None},
        {"estimate": float("inf")},
        {"lower": 0.6},
        {"upper": None},
        {"method": None},
        {"reason_code": "timeout"},
    ],
)
def test_invalid_score(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Score.from_json({**SCORE, **changes})


def dataset(sensitivity: str) -> DatasetManifest:
    return DatasetManifest.from_json(
        {
            "id": "sales",
            "revision": "1",
            "sha256": "0" * 64,
            "source_uri": "urn:example:sales",
            "license_ref": "MIT",
            "allowed_uses": ["evaluation"],
            "sensitivity": sensitivity,
            "group_key": "family",
            "schema_rev": "case@1",
        }
    )


def test_artifact_inherits_the_strictest_class() -> None:
    artifact = Artifact.from_json(ARTIFACT)
    assert inherited_class([dataset("public"), artifact]) is Sensitivity.RESTRICTED
    assert inherited_class([dataset("sensitive"), artifact]) is Sensitivity.SENSITIVE
    artifact.check_inputs([dataset("restricted"), dataset("public")])
    with pytest.raises(ValueError, match="report is restricted, but its inputs are sensitive"):
        artifact.check_inputs([dataset("public"), dataset("sensitive")])
    with pytest.raises(ValueError, match="no input"):
        artifact.check_inputs([])


@pytest.mark.parametrize(
    "uri",
    ["", "/etc/x", "../x", "a/../x", "a\\x", "C:/x", "file:///x", "https://user:secret@x.org/a"],
)
def test_unsafe_uri_is_rejected_without_repeating_it(uri: str) -> None:
    with pytest.raises(ValueError, match=r"^missing or invalid uri$"):
        Artifact.from_json({**ARTIFACT, "uri": uri})


def test_review_bound_to_digest() -> None:
    artifact = Artifact.from_json(ARTIFACT)
    review = Review.from_json(REVIEW)
    assert review.approves(artifact)
    assert not review.approves(dataclasses.replace(artifact, digest=Digest("2" * 64)))
    assert not Review.from_json({**REVIEW, "decision": "rejected"}).approves(artifact)


@pytest.mark.parametrize("changes", [{"rationale": " "}, {"reviewer_role": "Jane Doe"}])
def test_invalid_review(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Review.from_json({**REVIEW, **changes})
