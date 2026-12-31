"""Definition of a lab for the command line."""

import importlib
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from bb_contracts import Catalogue, ComponentSpec, Reference

from bb_bench.scorer import Grader, Label
from bb_bench.statistics import Aggregation
from bb_bench.strategy import Case, Example, Strategy

type Settings = Mapping[str, bool | int | float | str]


def _nothing() -> tuple[Example, ...]:
    return ()


@dataclass(frozen=True)
class Lab:
    """Everything that a study only refers to.

    A lab is reviewed code. The operator names it on the command line, and a study cannot
    choose it. The process that runs the strategies and the one that scores them both import
    the module, so the import must not read any label.

    Attributes:
        catalogue: Known protocols, components, datasets and splits.
        files: File or folder behind a dataset or a component. Before a run its digest has to
            match the manifest. Every dataset needs an entry.
        environment: Name and version of the environment.
        lockfile: Lockfile that the installation was created from.
        partition: Evaluated partition of the split.
        cases: Reads the cases. Cases of other partitions are left out.
        labels: Reads the reference labels. Only the process of the scorer calls it.
        graders: Rules for the metrics.
        strategy: Gets the components of a variant by role and its settings, and returns the
            factory of the strategy. The factory has to be importable from a module.
        training: Reads labelled cases of other partitions.
        aggregations: Rules for aggregations other than `mean` and `pr-auc`.
    """

    catalogue: Catalogue
    files: Mapping[Reference, Path]
    environment: Reference
    lockfile: Path
    partition: str
    cases: Callable[[], Iterable[Case]]
    labels: Callable[[], Iterable[Label]]
    graders: Mapping[Reference, Grader]
    strategy: Callable[[Mapping[str, ComponentSpec], Settings], Callable[[], Strategy]]
    training: Callable[[], Iterable[Example]] = _nothing
    aggregations: Mapping[str, Aggregation] = field(default_factory=dict)


def load_lab(name: str) -> Lab:
    """Import a lab by a name such as `my_lab.bootstrap:LAB`.

    Modules of the current folder are found after all installed ones.

    Raises:
        ValueError: If the name is malformed or does not lead to a lab.
        ImportError: If the module cannot be imported.
    """
    module, separator, attribute = name.partition(":")
    if not module or not separator or not attribute:
        raise ValueError(f"the lab {name!r} does not have the form module:NAME")
    folder = str(Path.cwd())
    if folder not in sys.path:
        sys.path.append(folder)
    lab = getattr(importlib.import_module(module), attribute, None)
    if not isinstance(lab, Lab):
        raise ValueError(f"{name} is not a Lab")
    return lab
