"""Exchange of records that belong together.

An import has three steps. The version is checked first, then the form of every record and
finally the links between the records. A later step never sees input that an earlier one
has rejected.
"""

import copy
import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Self

from bb_contracts.identity import Digest, Reference
from bb_contracts.manifests import DatasetManifest, SplitManifest
from bb_contracts.results import Artifact, Evidence, Prediction, Review, Score
from bb_contracts.schemas import BUNDLE_VERSION
from bb_contracts.specs import ComponentSpec, Pin, Protocol, RunSpec, _items, _list
from bb_contracts.studies import Catalogue, StudyPlan, _check
from bb_contracts.values import _fields

type Adapter = Callable[[dict[str, object]], dict[str, object]]

_SHOWN = 10  # A damaged bundle may have thousands of open links.


@dataclass(frozen=True, slots=True)
class Bundle:
    """Records that are exchanged together, with everything that they refer to.

    Attributes:
        protocols: Protocols of the studies.
        components: Components of the runs.
        datasets: Dataset manifests by reference.
        splits: Split manifests by reference.
        studies: Study plans.
        runs: Runs of the studies.
        predictions: Outcomes of the runs.
        evidence: Evidence of the predictions.
        scores: Metric values of the runs.
        artifacts: Files written by the runs.
        reviews: Decisions about the artifacts.
    """

    protocols: tuple[Protocol, ...] = ()
    components: tuple[ComponentSpec, ...] = ()
    datasets: tuple[tuple[Reference, DatasetManifest], ...] = ()
    splits: tuple[tuple[Reference, SplitManifest], ...] = ()
    studies: tuple[StudyPlan, ...] = ()
    runs: tuple[RunSpec, ...] = ()
    predictions: tuple[Prediction, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    scores: tuple[Score, ...] = ()
    artifacts: tuple[Artifact, ...] = ()
    reviews: tuple[Review, ...] = ()

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form and check every record on its own.

        Raises:
            ValueError: If the version is unknown or a record is malformed. The message
                names the place of the record.
        """
        version = _version_of(data)
        if version != BUNDLE_VERSION:
            raise ValueError(f"unknown schema_version: {version!r}")
        (
            _,
            protocols,
            components,
            datasets,
            splits,
            studies,
            runs,
            predictions,
            evidence,
            scores,
            artifacts,
            reviews,
        ) = _fields(
            data,
            "schema_version",
            "protocols",
            "components",
            "datasets",
            "splits",
            "studies",
            "runs",
            "predictions",
            "evidence",
            "scores",
            "artifacts",
            "reviews",
        )
        return cls(
            protocols=_records(protocols, Protocol.from_json, "protocols"),
            components=_records(components, ComponentSpec.from_json, "components"),
            datasets=_by_reference(datasets, DatasetManifest.from_json, "datasets"),
            splits=_by_reference(splits, SplitManifest.from_json, "splits"),
            studies=_records(studies, StudyPlan.from_json, "studies"),
            runs=_records(runs, RunSpec.from_json, "runs"),
            predictions=_records(predictions, Prediction.from_json, "predictions"),
            evidence=_records(evidence, Evidence.from_json, "evidence"),
            scores=_records(scores, Score.from_json, "scores"),
            artifacts=_records(artifacts, Artifact.from_json, "artifacts"),
            reviews=_records(reviews, Review.from_json, "reviews"),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with the current version."""
        return {
            "schema_version": BUNDLE_VERSION,
            "protocols": [item.to_json() for item in self.protocols],
            "components": [item.to_json() for item in self.components],
            "datasets": {str(ref): item.to_json() for ref, item in self.datasets},
            "splits": {str(ref): item.to_json() for ref, item in self.splits},
            "studies": [item.to_json() for item in self.studies],
            "runs": [item.to_json() for item in self.runs],
            "predictions": [item.to_json() for item in self.predictions],
            "evidence": [item.to_json() for item in self.evidence],
            "scores": [item.to_json() for item in self.scores],
            "artifacts": [item.to_json() for item in self.artifacts],
            "reviews": [item.to_json() for item in self.reviews],
        }

    def problems(self) -> list[str]:
        """Return every open link and every contradiction between two records.

        The environment and the configuration of a run are files outside the bundle, so
        their digests are not followed.
        """
        try:
            catalogue = Catalogue(
                protocols=self.protocols,
                components=self.components,
                datasets=dict(self.datasets),
                splits=dict(self.splits),
            )
        except ValueError as error:
            return [str(error)]  # The other links have no clear target in this case.
        found = [*self._repeated(), *self._study_problems(catalogue)]
        found += self._run_problems(catalogue)
        found += self._result_problems(catalogue)
        return found

    def _repeated(self) -> Iterator[str]:
        keys = [f"dataset {ref}" for ref, _ in self.datasets]
        keys += [f"split {ref}" for ref, _ in self.splits]
        keys += [f"study {item.study_id}" for item in self.studies]
        keys += [f"run {item.id}" for item in self.runs]
        keys += [f"prediction of {item.run_id} for {item.case_id}" for item in self.predictions]
        keys += [f"evidence {item.id}" for item in self.evidence]
        keys += [
            f"score {item.metric_ref} of {item.run_id} for {item.stratum or 'all cases'}"
            for item in self.scores
        ]
        keys += [f"artifact {item.id}" for item in self.artifacts]
        for key, count in Counter(keys).items():
            if count > 1:
                yield f"{key} appears {count} times"

    def _study_problems(self, catalogue: Catalogue) -> Iterator[str]:
        known = {dataset.sha256 for dataset in catalogue.datasets.values()}
        for reference, split in catalogue.splits.items():
            if split.dataset_digest not in known:
                yield f"split {reference} belongs to an unknown dataset"
        for plan in self.studies:
            try:
                _check(plan, catalogue)
            except ValueError as error:
                yield f"study {plan.study_id}: {error}"

    def _run_problems(self, catalogue: Catalogue) -> Iterator[str]:
        protocols = {ref: item.digest for ref, item in catalogue.protocols.items()}
        splits = {ref: item.digest for ref, item in catalogue.splits.items()}
        components = {item.fingerprint: item.ref for item in catalogue.components.values()}
        plans = {plan.study_id: plan for plan in self.studies}
        for run in self.runs:
            yield from _open_pin(f"run {run.id}: protocol", run.protocol_ref, protocols)
            yield from _open_pin(f"run {run.id}: split", run.split_ref, splits)
            roles: dict[str, Reference] = {}
            for part in run.components:
                reference = components.get(part.digest)
                if reference is None or reference.name != part.component_id.value:
                    yield f"run {run.id}: unknown component {part.component_id} as {part.role}"
                else:
                    roles[part.role] = reference
            plan = plans.get(run.study_id)
            if plan is None:
                yield f"run {run.id}: unknown study {run.study_id}"
            elif len(roles) == len(run.components) and not _planned(run, roles, plan):
                yield f"run {run.id} is not planned by the study {run.study_id}"

    def _result_problems(self, catalogue: Catalogue) -> Iterator[str]:
        runs = {run.id: run for run in self.runs}
        evidence = {item.id for item in self.evidence}
        digests = {item.digest for item in self.artifacts}
        metrics = {
            ref: {metric.ref for metric in protocol.metric_specs}
            for ref, protocol in catalogue.protocols.items()
        }
        for prediction in self.predictions:
            label = f"prediction for {prediction.case_id}"
            if prediction.run_id not in runs:
                yield f"{label}: unknown run {prediction.run_id}"
            for item in sorted(prediction.evidence_ids - evidence, key=str):
                yield f"{label}: unknown evidence {item}"
        for score in self.scores:
            run = runs.get(score.run_id)
            if run is None:
                yield f"score {score.metric_ref}: unknown run {score.run_id}"
            # An unknown protocol has already been reported with its run.
            elif score.metric_ref not in metrics.get(run.protocol_ref.ref, {score.metric_ref}):
                yield f"score {score.metric_ref} is not part of {run.protocol_ref.ref}"
        for review in self.reviews:
            if review.artifact_digest not in digests:
                yield f"review of an unknown artifact {review.artifact_digest}"


def import_bundle(text: str | bytes, *, adapters: Mapping[str, Adapter] | None = None) -> Bundle:
    """Read a bundle from a file or another system.

    Args:
        text: JSON text of the bundle.
        adapters: Conversions of older versions. The key is the version that an adapter
            reads. It returns the content in a newer version and works on a copy. Each
            adapter runs at most once.

    Returns:
        The bundle in the current version, with every link closed.

    Raises:
        ValueError: If the text is no strict JSON, if the version is unknown, if a record
            is malformed or if a link is open.
    """
    try:
        data = json.loads(text, object_pairs_hook=_distinct, parse_constant=_no_constant)
    except RecursionError as error:
        raise ValueError("the bundle is nested too deeply") from error
    remaining = dict(adapters or {})
    while (version := _version_of(data)) != BUNDLE_VERSION and version in remaining:
        data = remaining.pop(version)(copy.deepcopy(data))
    bundle = Bundle.from_json(data)
    problems = bundle.problems()
    if problems:
        more = f" and {len(problems) - _SHOWN} more" if len(problems) > _SHOWN else ""
        raise ValueError(f"inconsistent bundle: {'; '.join(problems[:_SHOWN])}{more}")
    return bundle


def _version_of(data: object) -> str:
    version = data.get("schema_version") if isinstance(data, dict) else None
    if not isinstance(version, str):
        raise ValueError("a bundle needs a schema_version")
    return version


def _distinct(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("an object contains a name twice")
    return data


def _no_constant(name: str) -> object:
    raise ValueError(f"{name} is not a JSON number")


def _records[T](data: object, read: Callable[[object], T], name: str) -> tuple[T, ...]:
    return tuple(_each(enumerate(_list(data)), read, name))


def _by_reference[T](
    data: object, read: Callable[[object], T], name: str
) -> tuple[tuple[Reference, T], ...]:
    items = _items(data, name)
    return tuple(
        zip([Reference.parse(key) for key, _ in items], _each(items, read, name), strict=True)
    )


def _each[T](
    items: Iterable[tuple[object, object]], read: Callable[[object], T], name: str
) -> Iterator[T]:
    for place, item in items:
        try:
            yield read(item)
        except ValueError as error:
            raise ValueError(f"{name}[{place}]: {error}") from error


def _open_pin(label: str, pin: Pin, known: Mapping[Reference, Digest]) -> Iterator[str]:
    if pin.ref not in known:
        yield f"{label} {pin.ref} is unknown"
    elif known[pin.ref] != pin.digest:
        yield f"{label} {pin.ref} has another content"


def _planned(run: RunSpec, roles: Mapping[str, Reference], plan: StudyPlan) -> bool:
    return (
        run.protocol_ref.ref == plan.protocol
        and run.split_ref.ref == plan.split
        and run.seed in plan.seeds
        and any(dict(variant.components) == dict(roles) for variant in plan.variants)
    )
