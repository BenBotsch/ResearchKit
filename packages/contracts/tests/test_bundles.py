import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from bb_contracts import Bundle, import_bundle

EXAMPLES = Path(__file__).resolve().parents[3] / "schemas" / "examples"


@pytest.fixture
def data() -> Any:
    return json.loads((EXAMPLES / "bundle.json").read_text(encoding="utf-8"))


def test_bundle_is_read_and_written_without_a_loss(data: Any) -> None:
    bundle = import_bundle(json.dumps(data))
    assert bundle.to_json() == data
    assert import_bundle(json.dumps(bundle.to_json()).encode()) == bundle
    assert Bundle.from_json(Bundle().to_json()) == Bundle()


OTHER = "d" * 64


def change(*path: Any, value: object) -> Callable[[Any], None]:
    def apply(data: Any) -> None:
        for key in path[:-1]:
            data = data[key]
        data[path[-1]] = value

    return apply


def repeat(field: str) -> Callable[[Any], None]:
    return lambda data: data[field].append(copy.deepcopy(data[field][0]))


def second_content(field: str, key: str, value: object) -> Callable[[Any], None]:
    def apply(data: Any) -> None:
        repeat(field)(data)
        data[field][1][key] = value

    return apply


@pytest.mark.parametrize(
    ("apply", "message"),
    [
        (second_content("protocols", "task", "Other task."), "two different contents"),
        (change("datasets", value={}), "belongs to an unknown dataset"),
        (change("datasets", value={}), "unresolved references: dataset fictional-sales@1"),
        (change("splits", value={}), "split paired-families@1 is unknown"),
        (change("protocols", value=[]), "protocol lex.temporal@1 is unknown"),
        (change("protocols", 0, "task", value="Other task."), "lex.temporal@1 has another content"),
        (change("components", value=[]), "unknown component rrf as retriever"),
        (change("components", 0, "params", value={}), "unknown component rrf as retriever"),
        (change("runs", 0, "components", 0, "component_id", value="bm25"), "component bm25"),
        (change("studies", value=[]), "unknown study lex-time-001"),
        (change("studies", 0, "failure_policy", value="undefined"), "failure_policy differs"),
        (change("runs", 0, "seed", value=18), "is not planned by the study"),
        (change("runs", 0, "components", 0, "role", value="reranker"), "is not planned"),
        (change("runs", 0, "split_ref", "digest", value=OTHER), "has another content"),
        (change("predictions", 0, "run_id", value="other"), "unknown run other"),
        (change("predictions", 0, "evidence_ids", value=["gone"]), "unknown evidence gone"),
        (change("scores", 0, "run_id", value="other"), "unknown run other"),
        (change("scores", 0, "metric_ref", value="recall@1"), "recall@1 is not part of"),
        (change("reviews", 0, "artifact_digest", value=OTHER), "review of an unknown artifact"),
        (repeat("studies"), "study lex-time-001 appears 2 times"),
        (repeat("runs"), r"run lex-time-001.hybrid.s17.a1 appears 2 times"),
        (repeat("predictions"), "for case-1 appears 2 times"),
        (repeat("evidence"), "evidence evidence-1 appears 2 times"),
        (repeat("scores"), "for boundary-date appears 2 times"),
        (repeat("artifacts"), "artifact report appears 2 times"),
    ],
)
def test_open_link_is_rejected(data: Any, apply: Callable[[Any], None], message: str) -> None:
    apply(data)
    Bundle.from_json(data)  # Every record is valid on its own.
    with pytest.raises(ValueError, match=f"inconsistent bundle: .*{message}"):
        import_bundle(json.dumps(data))


def test_two_scores_with_other_strata_are_allowed(data: Any) -> None:
    second_content("scores", "stratum", None)(data)
    assert len(import_bundle(json.dumps(data)).scores) == 2


def test_form_is_checked_before_the_links(data: Any) -> None:
    data["runs"] = []
    data["scores"][0]["n"] = -1
    with pytest.raises(ValueError, match=r"^scores\[0\]: missing or invalid n") as error:
        import_bundle(json.dumps(data))
    assert "run" not in str(error.value)


def test_place_of_a_manifest_is_its_reference(data: Any) -> None:
    data["datasets"]["fictional-sales@1"]["allowed_uses"] = []
    with pytest.raises(ValueError, match=r"^datasets\[fictional-sales@1\]: "):
        import_bundle(json.dumps(data))


def test_message_is_limited(data: Any) -> None:
    data["predictions"] = [{**data["predictions"][0], "run_id": f"r{i}"} for i in range(30)]
    with pytest.raises(ValueError, match=r"and 20 more$"):
        import_bundle(json.dumps(data))


@pytest.mark.parametrize("version", ["0.9", "1", "1.1", "2.0", ""])
def test_unknown_version(data: Any, version: str) -> None:
    # A newer version may have other fields, so the version is reported and not the field.
    data = {**data, "schema_version": version, "new_field": 1}
    with pytest.raises(ValueError, match="unknown schema_version"):
        import_bundle(json.dumps(data))


@pytest.mark.parametrize("text", ["[]", "{}", "1", '{"schema_version": 1.0}'])
def test_missing_version(text: str) -> None:
    with pytest.raises(ValueError, match="needs a schema_version"):
        import_bundle(text)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('{"schema_version": "1.0", "schema_version": "1.0"}', "name twice"),
        ('{"schema_version": NaN}', "NaN is not a JSON number"),
        ("[" * 200_000, "nested too deeply"),
        ("{", "Expecting"),
        (b"\xff\xfe\xff", "decode"),
    ],
)
def test_text_is_strict_json(text: str | bytes, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        import_bundle(text)


# No version before 1.0 was published. The older versions below exist only in these tests.
def from_0_8(data: dict[str, object]) -> dict[str, object]:
    return {**data, "schema_version": "0.9", "reviews": []}


def from_0_9(data: dict[str, object]) -> dict[str, object]:
    data["scores"] = data.pop("metrics")
    return {**data, "schema_version": "1.0"}


def test_older_versions_are_converted_step_by_step(data: Any) -> None:
    current = import_bundle(json.dumps({**data, "reviews": []}))
    old = {key: value for key, value in data.items() if key not in {"scores", "reviews"}}
    old |= {"schema_version": "0.8", "metrics": data["scores"]}
    adapters = {"0.8": from_0_8, "0.9": from_0_9}
    assert import_bundle(json.dumps(old), adapters=adapters) == current
    assert list(adapters) == ["0.8", "0.9"]
    with pytest.raises(ValueError, match=r"unknown schema_version: '0\.8'"):
        import_bundle(json.dumps(old), adapters={"0.9": from_0_9})


def test_converted_content_is_checked_as_well(data: Any) -> None:
    old = {**data, "schema_version": "0.9", "metrics": data["scores"], "runs": []}
    del old["scores"]
    with pytest.raises(ValueError, match="unknown run"):
        import_bundle(json.dumps(old), adapters={"0.9": from_0_9})


def test_adapter_without_progress_ends(data: Any) -> None:
    old = json.dumps({**data, "schema_version": "0.9"})
    with pytest.raises(ValueError, match=r"unknown schema_version: '0\.9'"):
        import_bundle(old, adapters={"0.9": lambda content: content})
