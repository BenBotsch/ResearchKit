"""Reference experiment as a small lab for the command line.

The methods come unchanged from `demo.py`. This module adds what a study only refers to.
"""

import json
from datetime import date
from functools import partial
from pathlib import Path

from bb_bench import Abstention, Answer, Case, Grader, Lab, Label
from bb_contracts import CaseId, Catalogue, GroupId, Reference, import_bundle

from examples.reference_experiment.demo import Latest, Query, Temporal, Version

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
METHODS = {Reference("latest", 1): Latest, Reference("temporal", 1): Temporal}


class Retrieval:
    """Adapter between a method of the demo and the port of the runner."""

    def __init__(self, method):
        self.method = method()
        self.corpus = tuple(
            Version(item["key"], date.fromisoformat(item["start"]), _day(item["end"]))
            for item in _read("corpus.json")
        )

    def predict(self, data, *, seed):
        """Return the version for a day. The demo has no reason for a missing answer."""
        key = self.method.predict(Query("", "", _day(data["at"])), self.corpus)
        return Abstention("no_single_version") if key is None else Answer(key)


def cases():
    """Read the questions without their labels."""
    return [
        Case.from_record(item, id_field="key", group_field="family", inputs=["at"])
        for item in _read("cases.json")
    ]


def labels():
    """Read the reference labels. Only the scorer calls this function."""
    families = {item["key"]: item["family"] for item in _read("cases.json")}
    return [
        Label(CaseId(key), GroupId(families[key]), value)
        for key, value in _read("labels.json").items()
    ]


def strategy(components, settings):
    """Return the factory of the method behind the role `retriever`."""
    return partial(Retrieval, METHODS[components["retriever"].ref])


def _read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _day(text):
    return None if text is None else date.fromisoformat(text)


BUNDLE = import_bundle((HERE / "catalogue.json").read_bytes())
LAB = Lab(
    catalogue=Catalogue(
        protocols=BUNDLE.protocols,
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    ),
    files={
        Reference("constructed-versions", 1): DATA,
        **dict.fromkeys(METHODS, HERE / "demo.py"),
    },
    environment=Reference("researchkit-workspace", 1),
    lockfile=HERE.parent.parent / "uv.lock",
    partition="test",
    cases=cases,
    labels=labels,
    graders={
        Reference("hit_rate", 1): Grader(lambda answer, label: float(answer == label), missing=0)
    },
    strategy=strategy,
)
