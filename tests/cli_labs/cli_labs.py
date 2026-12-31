"""Variants of the reference lab for the tests of the command line."""

import os
from dataclasses import replace
from functools import partial

from bb_bench import Abstention, Answer, Grader
from bb_contracts import Catalogue, Reference

from examples.reference_experiment.lab import BUNDLE, LAB, Retrieval


class Unstable(Retrieval):
    """Fail for one question and abstain for another one."""

    def predict(self, data, *, seed):
        if data["at"] == "2022-01-01":
            raise KeyError(data["at"])
        if data["at"] == "2023-12-31":
            return Abstention("not_sure")
        return super().predict(data, seed=seed)


class Repaired(Retrieval):
    """Start only after the operator has repaired something."""

    def __init__(self, method):
        if "REPAIRED" not in os.environ:
            raise RuntimeError("not repaired")
        super().__init__(method)


def _strategy(kind, components, settings):
    return partial(kind, LAB.strategy(components, settings).args[0])


def _grade(answer, label):
    if "REPAIRED" not in os.environ:
        raise RuntimeError("not repaired")
    return float(answer == label)


PROTOCOL = BUNDLE.protocols[0]
OTHER = replace(PROTOCOL, version=2, stop_rules=("Stop after one error.",))

UNSTABLE = replace(LAB, strategy=partial(_strategy, Unstable))
REPAIRED = replace(LAB, strategy=partial(_strategy, Repaired))
GRADER = replace(LAB, graders={Reference("hit_rate", 1): Grader(_grade, missing=0)})
OTHER_SOFTWARE = replace(LAB, environment=Reference("other", 1))
CHANGED_DATA = replace(LAB, files={**LAB.files, Reference("constructed-versions", 1): LAB.lockfile})
NO_FILES = replace(LAB, files={})
OTHER_PROTOCOL = replace(
    LAB,
    catalogue=Catalogue(
        protocols=(PROTOCOL, OTHER),
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    ),
)
SECOND = replace(PROTOCOL.metric_specs[0], name="hits")
TWO_METRICS = replace(
    LAB,
    catalogue=Catalogue(
        protocols=(replace(PROTOCOL, metric_specs=(*PROTOCOL.metric_specs, SECOND)),),
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    ),
    graders=dict.fromkeys(
        (Reference("hit_rate", 1), SECOND.ref), LAB.graders[Reference("hit_rate", 1)]
    ),
)
NOT_A_LAB = Answer("x")
