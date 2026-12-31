"""JSON Schemas of the contracts, built from the patterns and enumerations of the code.

The files in `schemas/v1/` are written from this module. A schema covers the form of a
record. Rules that compare two parts of a document are checked by the Python contracts.
"""

import re
from enum import StrEnum

from bb_contracts.identity import _MAX_LENGTH, Digest
from bb_contracts.identity import _NAME as _NAME_TEXT
from bb_contracts.manifests import (
    _LICENSE,
    _MAX_SEED,
    _NAME,
    _REASON,
    _REVISION,
    _SOURCE,
    Sensitivity,
)
from bb_contracts.results import (
    _MAX_COUNT,
    _MEDIA_TYPE,
    _PATH,
    Decision,
    PredictionStatus,
    Relation,
    ScoreStatus,
)
from bb_contracts.specs import _ENTRYPOINT, Direction, MissingPolicy
from bb_contracts.studies import _SCHEMA_VERSION, _VARIANT, Network
from bb_contracts.values import _DAY, _JURISDICTION, _RFC3339, _UNIT

type Schema = dict[str, object]

BUNDLE_VERSION = "1.0"
_DIALECT = "https://json-schema.org/draft/2020-12/schema"
_LIMIT = re.compile(r"\(\?=\.\{1,([0-9]+)\}\$\)")
_NULL: Schema = {"type": "null"}
_NOT_NULL: Schema = {"not": {"type": "null"}}


def json_schemas() -> dict[str, Schema]:
    """Return a new copy of every schema by name, for example `score`.

    Every schema is complete on its own and refers to no other file.
    """
    records = _records()
    # The minimal format of the guide. It has no Python contract, because `Score` replaces it.
    minimal = _object(
        {
            "run_id": {"type": "string", "minLength": 1},
            "metric": _ref("reference"),
            "n": {"type": "integer", "minimum": 0},
            "estimate": {"type": ["number", "null"]},
            "status": _enum(ScoreStatus),
        },
        "Minimal value of one metric. The full format is score.schema.json.",
    )
    minimal |= _when_ok({"estimate": {"type": "number"}, "n": {"minimum": 1}}, {"estimate": _NULL})
    documents = {**records, "bundle": _bundle(), "metric_result": minimal}
    shared = {**_shared(), **records}
    return {name: _document(schema, shared) for name, schema in sorted(documents.items())}


def _document(schema: Schema, shared: dict[str, Schema]) -> Schema:
    """Add the dialect and exactly the shared definitions that the schema needs."""
    needed: set[str] = set()
    open_names = _references(schema)
    while open_names:
        needed |= open_names
        open_names = set().union(*(_references(shared[name]) for name in open_names)) - needed
    document = {"$schema": _DIALECT, **schema}
    if needed:
        document["$defs"] = {name: shared[name] for name in shared if name in needed}
    return document


def _references(schema: object) -> set[str]:
    if isinstance(schema, dict):
        own = {str(schema["$ref"]).rpartition("/")[2]} if "$ref" in schema else set()
        return own.union(*(_references(value) for value in schema.values()))
    if isinstance(schema, list):
        return set().union(*(_references(item) for item in schema))
    return set()


def _shared() -> dict[str, Schema]:
    return {
        "name": _matching(_NAME),
        "digest": _matching(Digest._pattern),
        "reference": {
            "type": "string",
            "pattern": f"^(?=[^@]{{1,{_MAX_LENGTH}}}@){_NAME_TEXT}@[1-9][0-9]*$",
        },
        "line": _matching(_REASON),
        "version": {"type": "integer", "minimum": 1},
        "seed": {"type": "integer", "minimum": 0, "maximum": _MAX_SEED},
        "pin": _object({"ref": _ref("reference"), "digest": _ref("digest")}),
        "missing_policy": _enum(MissingPolicy),
        "metric_spec": _object(
            {
                "name": _ref("name"),
                "version": _ref("version"),
                "unit": _matching(_UNIT),
                "direction": _enum(Direction),
                "population": _ref("line"),
                "aggregation": _ref("name"),
                "missing_policy": _ref("missing_policy"),
            }
        ),
        "timestamp": _matching(_RFC3339),
        "calendar_day": _object({"day": _matching(_DAY), "jurisdiction": _matching(_JURISDICTION)}),
    }


def _records() -> dict[str, Schema]:
    return {
        "component_spec": _object(
            {
                "id": _ref("name"),
                "version": _ref("version"),
                "kind": _ref("name"),
                "entrypoint": _matching(_ENTRYPOINT),
                "digest": _ref("digest"),
                "params": _map({"type": ["boolean", "number", "string"]}),
                "capabilities": _set("name"),
                "license_ref": _matching(_LICENSE),
            },
            "Resolved version of a component. The digest covers its files, not its settings.",
        ),
        "protocol": _object(
            {
                "id": _ref("name"),
                "version": _ref("version"),
                "task": _ref("line"),
                "input_schema": _ref("reference"),
                "label_schema": _ref("reference"),
                "metric_specs": {"type": "array", "minItems": 1, "items": _ref("metric_spec")},
                "budget": _map(
                    _object({"value": {"type": "number", "minimum": 0}, "unit": _matching(_UNIT)}),
                    minProperties=1,
                ),
                "stop_rules": _set("line"),
            },
            "Rules of a comparison, fixed before the first result. "
            "The contract layer also checks that no metric is named twice.",
        ),
        "dataset_manifest": _object(
            {
                "id": _ref("name"),
                "revision": _matching(_REVISION),
                "sha256": _ref("digest", "Digest of the data, not of this manifest."),
                "source_uri": _matching(_SOURCE),
                "license_ref": _matching(_LICENSE),
                "allowed_uses": _set("name", minItems=1),
                "sensitivity": _enum(Sensitivity),
                "group_key": _ref("name"),
                "schema_rev": _ref("reference"),
            },
            "Origin, permitted use and content of one dataset revision.",
        ),
        "split_manifest": _object(
            {
                "id": _ref("name"),
                "dataset_digest": _ref("digest"),
                "method": _ref("reference"),
                "seed": _ref("seed"),
                "partitions": _map(_set("name", minItems=1), minProperties=1),
                "exclusions": {
                    "type": "array",
                    "items": _object({"group": _ref("name"), "reason": _ref("line")}),
                },
                "digest": _ref("digest", "Digest of all fields except id and digest."),
            },
            "Assignment of whole groups to partitions. The contract layer also checks "
            "that no group is assigned twice and that the digest matches.",
        ),
        "study_plan": _study_plan(),
        "run_spec": _object(
            {
                "id": _ref("name", "Names the execution. It is not part of the fingerprint."),
                "study_id": _ref("name"),
                "protocol_ref": _ref("pin"),
                "components": {
                    "type": "array",
                    "minItems": 1,
                    "items": _object(
                        {
                            "role": _ref("name"),
                            "component_id": _ref("name"),
                            "digest": _ref("digest", "Fingerprint of the ComponentSpec."),
                        }
                    ),
                },
                "seed": _ref("seed"),
                "split_ref": _ref("pin"),
                "environment_ref": _ref("pin"),
                "config_digest": _ref("digest", "Digest of the archived resolved configuration."),
            },
            "One planned execution with all inputs pinned. "
            "The contract layer also checks that no role appears twice.",
        ),
        "prediction": _prediction(),
        "evidence": _object(
            {
                "id": _ref("name"),
                "source_snapshot": _ref("digest"),
                "locator": _ref("line"),
                "extracted_at": _ref("timestamp"),
                "valid_from": _optional("calendar_day"),
                "valid_to": _optional("calendar_day"),
                "relation": _enum(Relation),
            },
            "Concrete place in a fixed state of a source. The validity ends before valid_to. "
            "The contract layer also checks the order of the days.",
        ),
        "score": _score(),
        "artifact": _object(
            {
                "id": _ref("name"),
                "uri": {"anyOf": [_matching(_PATH), _matching(_SOURCE)]},
                "media_type": _matching(_MEDIA_TYPE),
                "size_bytes": {"type": "integer", "minimum": 0, "maximum": _MAX_COUNT},
                "digest": _ref("digest"),
                "access_class": _enum(Sensitivity),
                "retention": _ref("name"),
            },
            "File written by a run. "
            "The contract layer also compares the access class with the inputs.",
        ),
        "review": _object(
            {
                "artifact_digest": _ref("digest"),
                "reviewer_role": _ref("name", "Role, never the name of a person."),
                "decision": _enum(Decision),
                "rationale": _ref("line"),
                "reviewed_at": _ref("timestamp"),
            },
            "Decision about exactly one content. "
            "A changed artifact has another digest and needs a new review.",
        ),
    }


def _study_plan() -> Schema:
    plain: Schema = {"type": ["boolean", "number"]}
    variant: Schema = {
        "type": "object",
        "required": ["id"],
        "propertyNames": _ref("name"),
        "properties": {"id": _matching(_VARIANT)},
        "additionalProperties": {"anyOf": [plain, _ref("reference")]},
        # A variant without any component is rejected.
        "not": {"properties": {"id": True}, "additionalProperties": plain},
    }
    return _object(
        {
            "schema_version": {"const": _SCHEMA_VERSION},
            "study_id": _ref("name"),
            "protocol": _ref("reference"),
            "dataset": _ref("reference"),
            "split": _ref("reference"),
            "variants": {"type": "array", "minItems": 1, "items": variant},
            "fixed": _map({"type": ["boolean", "number", "string"]}),
            "seeds": _set("seed", minItems=1),
            "primary": _ref("reference"),
            "resampling_unit": _ref("name"),
            "failure_policy": _ref("missing_policy"),
            "network": _enum(Network),
        },
        "Planned comparison. In a variant a text is a reference to a component, and its key "
        "is the role. The contract layer also checks repeated names.",
    )


def _prediction() -> Schema:
    schema = _object(
        {
            "run_id": _ref("name"),
            "case_id": _ref("name"),
            "status": _enum(PredictionStatus),
            "value": True,
            "confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
            "evidence_ids": _set("name"),
            "reason_code": _optional("name"),
        },
        "Outcome of one run for one case. "
        "An abstention and a failure have no value and always a reason.",
    )
    return schema | _when_ok(
        {"value": _NOT_NULL, "reason_code": _NULL},
        {"value": _NULL, "confidence": _NULL, "reason_code": _NOT_NULL},
    )


def _score() -> Schema:
    number_or_null: Schema = {"type": ["number", "null"]}
    bounds = ("lower", "upper", "method")
    schema = _object(
        {
            "run_id": _ref("name"),
            "metric_ref": _ref("reference"),
            "stratum": _optional("name"),
            "status": _enum(ScoreStatus),
            "n": {"type": "integer", "minimum": 0, "maximum": _MAX_COUNT},
            "estimate": number_or_null,
            "lower": number_or_null,
            "upper": number_or_null,
            "method": _optional("reference"),
            "reason_code": _optional("name"),
        },
        "Value of one metric for one run. A missing value has a reason. "
        "The contract layer also checks the order of the bounds.",
    )
    schema |= _when_ok(
        {"estimate": {"type": "number"}, "n": {"minimum": 1}, "reason_code": _NULL},
        {"estimate": _NULL, **dict.fromkeys(bounds, _NULL), "reason_code": _NOT_NULL},
    )
    # The bounds and their method appear together or not at all.
    schema["oneOf"] = [
        {"properties": dict.fromkeys(bounds, _NULL)},
        {"properties": dict.fromkeys(bounds, _NOT_NULL)},
    ]
    return schema


def _bundle() -> Schema:
    def records(name: str) -> Schema:
        return {"type": "array", "items": _ref(name)}

    def by_reference(name: str) -> Schema:
        return {
            "type": "object",
            "propertyNames": _ref("reference"),
            "additionalProperties": _ref(name),
        }

    return _object(
        {
            "schema_version": {"const": BUNDLE_VERSION},
            "protocols": records("protocol"),
            "components": records("component_spec"),
            "datasets": by_reference("dataset_manifest"),
            "splits": by_reference("split_manifest"),
            "studies": records("study_plan"),
            "runs": records("run_spec"),
            "predictions": records("prediction"),
            "evidence": records("evidence"),
            "scores": records("score"),
            "artifacts": records("artifact"),
            "reviews": records("review"),
        },
        "Records that are exchanged together. "
        "The contract layer also checks that every link leads to a record of the bundle.",
    )


def _object(properties: Schema, description: str | None = None) -> Schema:
    """Return an object schema in which every field is required and no other is allowed."""
    start: Schema = {} if description is None else {"description": description}
    return start | {
        "type": "object",
        "additionalProperties": False,
        "required": list(properties),
        "properties": properties,
    }


def _map(values: Schema, **limits: int) -> Schema:
    return {
        "type": "object",
        **limits,
        "propertyNames": _ref("name"),
        "additionalProperties": values,
    }


def _set(name: str, **limits: int) -> Schema:
    return {"type": "array", **limits, "uniqueItems": True, "items": _ref(name)}


def _when_ok(then: Schema, otherwise: Schema) -> Schema:
    return {
        "if": {"properties": {"status": {"const": "ok"}}},
        "then": {"properties": then},
        "else": {"properties": otherwise},
    }


def _ref(name: str, description: str | None = None) -> Schema:
    reference: Schema = {"$ref": f"#/$defs/{name}"}
    return reference if description is None else {**reference, "description": description}


def _optional(name: str) -> Schema:
    return {"anyOf": [_ref(name), _NULL]}


def _enum(kind: type[StrEnum]) -> Schema:
    return {"enum": [item.value for item in kind]}


def _matching(pattern: re.Pattern[str]) -> Schema:
    """Translate a pattern for the whole text. A leading length limit becomes `maxLength`."""
    text = pattern.pattern
    limit = _LIMIT.match(text)
    if limit is None:
        return {"type": "string", "pattern": f"^{text}$"}
    return {
        "type": "string",
        "maxLength": int(limit[1]),
        "pattern": f"^{text[limit.end() :]}$",
    }
