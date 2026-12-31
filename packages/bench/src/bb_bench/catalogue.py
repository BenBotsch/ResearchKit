"""Loading of strategies that were approved before the import.

Installed packages announce strategies through entry points. Reading an entry point runs no
code of the package, so every check takes place before the first import.
"""

import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from importlib.metadata import EntryPoint, distributions

from bb_contracts import ComponentSpec, Reference

STRATEGY_GROUP = "bb_research.strategies.v1"

_DISTRIBUTION = re.compile(r"(?i)(?=.{1,128}$)[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?")
_VERSION = re.compile(r"[!-~]{1,128}")
_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")

type _Entry = tuple[str, str, str, str]


@dataclass(frozen=True, slots=True)
class ApprovedStrategy:
    """Entry point that a reviewed catalogue permits.

    Attributes:
        distribution: Name of the installed package. Case and separators do not matter.
        version: Exact version of the package, compared as text.
        name: Name of the entry point.
        component: Component behind the entry point. Its `entrypoint` is the expected target.
    """

    distribution: str
    version: str
    name: str
    component: ComponentSpec

    def __post_init__(self) -> None:
        for pattern, field in (
            (_DISTRIBUTION, "distribution"),
            (_VERSION, "version"),
            (_NAME, "name"),
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not pattern.fullmatch(value):
                raise ValueError(f"invalid {field}: {value!r}")
        if not isinstance(self.component, ComponentSpec):
            raise TypeError("component has to be a ComponentSpec")
        object.__setattr__(self, "distribution", _normalized(self.distribution))

    @property
    def _entry(self) -> _Entry:
        return self.distribution, self.version, self.name, self.component.entrypoint


def load_strategies(
    approved: Iterable[ApprovedStrategy], components: Iterable[ComponentSpec]
) -> dict[Reference, Callable[..., object]]:
    """Check all installed strategies and import the selected ones.

    The function returns classes or factories and creates no object. The composition root of
    the caller does that.

    Args:
        approved: Reviewed catalogue. It belongs into the code or the reviewed configuration
            of a lab and never into the input of a user.
        components: Components of the study that are strategies. Their `entrypoint` is only
            compared with the catalogue and never imported.

    Returns:
        The imported classes or factories by reference.

    Raises:
        ValueError: If an installed entry is unknown or appears twice, or if a component is
            not approved in this form or not installed. Nothing was imported in this case.
        TypeError: If an imported target cannot be called.
    """
    permitted: dict[Reference, ApprovedStrategy] = {}
    for strategy in approved:
        if permitted.setdefault(strategy.component.ref, strategy) != strategy:
            raise ValueError(f"{strategy.component.ref} is approved with two different contents")
    installed = _installed()

    problems = [
        f"entry point {name!r} appears {count} times"
        for name, count in Counter(entry[2] for entry, _ in installed).items()
        if count > 1
    ]
    known = {strategy._entry for strategy in permitted.values()}
    problems += [
        f"{distribution} {version} announces {name!r} for {target!r}, which is not approved"
        for (distribution, version, name, target), _ in installed
        if (distribution, version, name, target) not in known
    ]
    entry_points = dict(installed)
    selected: dict[Reference, EntryPoint] = {}
    for component in components:
        match = permitted.get(component.ref)
        if match is None:
            problems.append(f"component {component.ref} is not approved")
        elif match.component.fingerprint != component.fingerprint:
            problems.append(f"component {component.ref} differs from the approved content")
        elif match._entry not in entry_points:
            problems.append(f"component {component.ref} is not installed")
        else:
            selected[component.ref] = entry_points[match._entry]
    if problems:
        raise ValueError(f"strategies were not loaded: {'; '.join(problems)}")

    loaded = {reference: entry_point.load() for reference, entry_point in selected.items()}
    for reference, target in loaded.items():
        if not callable(target):
            raise TypeError(f"the target of {reference} cannot be called")
    return loaded


def _installed() -> list[tuple[_Entry, EntryPoint]]:
    """Return every announced strategy.

    `importlib.metadata.entry_points` hides a second copy of a package, so the packages are
    read one by one. A folder that is listed twice in `sys.path` counts once.
    """
    return [
        ((_normalized(str(package.name)), package.version, entry.name, entry.value), entry)
        for package in distributions(path=list(dict.fromkeys(sys.path)))
        for entry in package.entry_points
        if entry.group == STRATEGY_GROUP
    ]


def _normalized(name: str) -> str:
    """Return the normalized form of a package name as defined by PyPA."""
    return re.sub(r"[-_.]+", "-", name).lower()
