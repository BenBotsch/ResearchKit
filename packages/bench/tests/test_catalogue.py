"""Strategies are checked against the approved catalogue before anything is imported."""

import importlib
import sys
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from bb_bench import STRATEGY_GROUP, ApprovedStrategy, load_strategies
from bb_contracts import ComponentId, ComponentSpec, Digest

LAB = Path(__file__).parent / "sample_lab"
TARGET = "sample_lab.adapters:FileRetriever"
COMPONENT = ComponentSpec(
    id=ComponentId("file_retriever"),
    version=1,
    kind="retriever",
    entrypoint=TARGET,
    digest=Digest("a" * 64),
    params=(),
    capabilities=frozenset({"offline"}),
    license_ref="MIT",
)
APPROVED = ApprovedStrategy("sample-lab", "1.0", "files", COMPONENT)

type Install = Callable[..., Path]


def loaded_modules() -> list[str]:
    return [name for name in sys.modules if name.partition(".")[0] == "sample_lab"]


def forget_lab() -> None:
    for name in loaded_modules():
        del sys.modules[name]


@pytest.fixture
def install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Install]:
    """Write the metadata of an installed package. The code of the lab can be imported."""
    forget_lab()
    monkeypatch.syspath_prepend(LAB)

    def write(
        entries: str = f"files = {TARGET}",
        *,
        name: str = "Sample_Lab",
        version: str = "1.0",
        site: str = "site",
        group: str = STRATEGY_GROUP,
    ) -> Path:
        folder = tmp_path / site
        info = folder / f"{name}-{version}.dist-info"
        info.mkdir(parents=True)
        metadata = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
        (info / "METADATA").write_text(metadata, encoding="utf-8")
        (info / "entry_points.txt").write_text(f"[{group}]\n{entries}\n", encoding="utf-8")
        monkeypatch.syspath_prepend(folder)
        return folder

    yield write
    forget_lab()


def assert_stops(message: str, *, component: ComponentSpec = COMPONENT) -> None:
    with pytest.raises(ValueError, match=message):
        load_strategies([APPROVED], [component])
    assert not loaded_modules()


def test_approved_entry_is_imported(install: Install) -> None:
    install()
    assert not loaded_modules()
    loaded = load_strategies([APPROVED], [COMPONENT])
    assert loaded == {COMPONENT.ref: sys.modules["sample_lab.adapters"].FileRetriever}


def test_unselected_entry_is_not_imported(install: Install) -> None:
    install()
    assert load_strategies([APPROVED], []) == {}
    assert not loaded_modules()


@pytest.mark.parametrize(
    "package",
    [
        {"entries": f"files = {TARGET}\nother = sample_lab.other:Other"},
        {"entries": f"renamed = {TARGET}"},
        {"version": "1.0.1"},
        {"name": "another-lab"},
    ],
)
def test_unknown_entry_stops(install: Install, package: dict[str, str]) -> None:
    install(**package)
    assert_stops("is not approved")


def test_unknown_entry_stops_without_a_selection(install: Install) -> None:
    install(version="2.0")
    with pytest.raises(ValueError, match="is not approved"):
        load_strategies([APPROVED], [])


@pytest.mark.parametrize("name", ["Sample_Lab", "another-lab"])
def test_duplicate_entry_stops(install: Install, name: str) -> None:
    install()
    install(name=name, site="second")
    assert_stops("'files' appears 2 times")


def test_folder_listed_twice_is_no_duplicate(
    install: Install, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = install()
    monkeypatch.setattr(sys, "path", [*sys.path, str(folder)])
    assert COMPONENT.ref in load_strategies([APPROVED], [COMPONENT])


@pytest.mark.parametrize("target", ["sample_lab.adapters:Other", f"{TARGET} [extra]"])
def test_wrong_target_stops(install: Install, target: str) -> None:
    install(f"files = {target}")
    assert_stops("is not approved")


def test_missing_package_stops(install: Install) -> None:
    install(group="another.group")
    assert_stops("is not installed")


def test_unapproved_component_stops(install: Install) -> None:
    install()
    assert_stops("file_retriever@2 is not approved", component=replace(COMPONENT, version=2))


@pytest.mark.parametrize("change", [{"entrypoint": "os:system"}, {"params": (("top_k", 5),)}])
def test_import_path_of_the_study_is_only_compared(
    install: Install, change: dict[str, object]
) -> None:
    install()
    assert_stops("differs from the approved", component=replace(COMPONENT, **change))


def test_all_problems_are_reported_at_once(install: Install) -> None:
    install()
    install("other = os:system", name="another-lab", site="second")
    with pytest.raises(ValueError, match=r"os:system.*file_retriever@3 is not approved"):
        load_strategies([APPROVED], [replace(COMPONENT, version=3)])


def test_contradicting_approvals_stop() -> None:
    with pytest.raises(ValueError, match="two different contents"):
        load_strategies([APPROVED, replace(APPROVED, version="1.1")], [])


def test_target_has_to_be_callable(install: Install) -> None:
    target = "sample_lab.adapters:NOT_CALLABLE"
    install(f"files = {target}")
    component = replace(COMPONENT, entrypoint=target)
    with pytest.raises(TypeError, match="cannot be called"):
        load_strategies([replace(APPROVED, component=component)], [component])


@pytest.mark.parametrize(
    "change", [{"distribution": "a b"}, {"version": ""}, {"name": "a:b"}, {"name": 1}]
)
def test_malformed_approval_is_rejected(change: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="invalid"):
        replace(APPROVED, **change)


class FakeRetriever:
    """Retriever with fixed answers."""

    def search(self, query: str, limit: int) -> list[str]:
        return ["both", "one"][:limit] if "red" in query else []


@pytest.mark.parametrize("kind", ["fake", "real"])
def test_retriever_contract(kind: str, install: Install, tmp_path: Path) -> None:
    if kind == "fake":
        retriever = FakeRetriever()
    else:
        install()
        documents = {"both": "red house", "one": "red car", "none": "blue sky"}
        for name, text in documents.items():
            (tmp_path / f"{name}.txt").write_text(text, encoding="utf-8")
        bootstrap = importlib.import_module("sample_lab.bootstrap")
        retriever = bootstrap.build_retriever([APPROVED], COMPONENT, tmp_path)
    assert retriever.search("red house", 5) == ["both", "one"]
    assert retriever.search("red house", 1) == ["both"]
    assert retriever.search("green", 5) == []
