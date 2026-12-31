"""The archive replaces the registry and refuses files from an unknown supplier."""

import json
import os
import shutil
import subprocess
import tomllib
import zipfile
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
import wheel_archive
from wheel_archive import REQUIREMENTS, SBOM, SUMS, build, unknown_suppliers, verify

ROOT = Path(__file__).resolve().parent.parent
CONSUMER = """
[project]
name = "small-lab"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["bb-research-testkit>=0.1.0.dev0"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
"""
# Every module is imported, because a missing dependency may appear in only one of them.
IMPORT_ALL = """
import importlib, pkgutil
for name in ("bb_contracts", "bb_bench", "bb_artifacts", "bb_interview", "bb_testkit"):
    package = importlib.import_module(name)
    print(package.__file__)
    for module in pkgutil.walk_packages(package.__path__, f"{name}."):
        print(importlib.import_module(module.name).__file__)
"""


class Machine:
    """Fresh environment without a registry, a cache or the workspace."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.venv = folder / "venv"
        self.python = self.venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        created = self.uv("venv", "--no-project", "--python", "3.12", self.venv)
        assert created.returncode == 0, created.stderr

    def uv(self, *arguments: str | Path) -> subprocess.CompletedProcess[str]:
        return self.run(os.environ.get("UV") or shutil.which("uv") or "uv", *arguments)

    def run(self, *command: str | Path) -> subprocess.CompletedProcess[str]:
        hidden = {"VIRTUAL_ENV", "PYTHONPATH"}
        return subprocess.run(
            [str(part) for part in command],
            cwd=self.folder,
            env={k: v for k, v in os.environ.items() if k not in hidden} | {"UV_OFFLINE": "1"},
            capture_output=True,
            text=True,
            check=False,
            timeout=100,
        )

    def install(self, archive: Path, *packages: str | Path) -> subprocess.CompletedProcess[str]:
        return self.uv(
            *("pip", "install", "--python", self.python, "--no-cache"),
            *("--no-index", "--find-links", archive, "--constraints", archive / REQUIREMENTS),
            *(packages or ("--requirements", archive / REQUIREMENTS)),
        )


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    folder = tmp_path / "machine"
    folder.mkdir()
    return Machine(folder)


@pytest.fixture
def changed(archive: Path, tmp_path: Path) -> Path:
    """Return a copy of the archive that a test may damage."""
    return shutil.copytree(archive, tmp_path / "changed")


def contracts(folder: Path) -> Path:
    (wheel,) = folder.glob("bb_research_contracts-*.whl")
    return wheel


def forge(wheel: Path) -> None:
    """Add a file to a wheel. The wheel stays valid for an installer without hashes."""
    with zipfile.ZipFile(wheel, "a") as file:
        file.writestr("bb_contracts/added.py", "")


def declare(folder: Path) -> None:
    """Write new checksums, as an attacker with access to the folder would."""
    lines = [
        f"{sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        for path in sorted(folder.iterdir())
        if path.name != SUMS
    ]
    (folder / SUMS).write_text("".join(lines), "utf-8", newline="\n")


def test_install_without_workspace(archive: Path, machine: Machine) -> None:
    installed = machine.install(archive)
    assert installed.returncode == 0, installed.stderr
    result = machine.run(machine.python, "-I", "-c", IMPORT_ALL)
    assert result.returncode == 0, result.stderr
    files = [Path(line).resolve() for line in result.stdout.splitlines()]
    assert len(files) > 20
    assert all(file.is_relative_to(machine.venv.resolve()) for file in files)


def test_missing_wheel_is_not_hidden(changed: Path, machine: Machine) -> None:
    contracts(changed).unlink()
    result = machine.install(changed, "bb-research-bench")
    assert result.returncode != 0
    assert "bb-research-contracts" in result.stderr


def test_offline_archive_install(archive: Path, machine: Machine) -> None:
    """A lab is built and installed while the registry cannot be reached."""
    lab = machine.folder / "lab"
    (lab / "src/small_lab").mkdir(parents=True)
    (lab / "pyproject.toml").write_text(CONSUMER, "utf-8")
    (lab / "src/small_lab/__init__.py").write_text("from bb_testkit import FakeClock\n", "utf-8")
    built = machine.uv(
        *("build", lab, "--wheel", "--out-dir", lab / "dist", "--no-cache"),
        *("--no-index", "--find-links", archive),
        *("--build-constraints", archive / REQUIREMENTS, "--require-hashes"),
    )
    assert built.returncode == 0, built.stderr
    installed = machine.install(archive, *(lab / "dist").glob("*.whl"))
    assert installed.returncode == 0, installed.stderr
    result = machine.run(machine.python, "-I", "-c", "import small_lab; small_lab.FakeClock()")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("packages", [(), ("bb-research-bench",)])
def test_forged_wheel_is_not_installed(
    changed: Path, machine: Machine, packages: tuple[str, ...]
) -> None:
    forge(contracts(changed))
    result = machine.install(changed, *packages)
    assert result.returncode != 0
    assert "hash" in result.stderr.lower()


def test_archive_is_complete(archive: Path) -> None:
    assert verify(archive) == []
    sbom = json.loads((archive / SBOM).read_bytes())
    names = {item["name"] for item in sbom["components"]}
    ours = {"bb-research-artifacts", "bb-research-bench", "bb-research-contracts"}
    assert ours | {"bb-research-interview", "bb-research-testkit"} < names
    assert "hatchling" in names
    assert "pytest" not in names
    assert len(names) == len(list(archive.glob("*.whl")))


def test_archive_is_reproducible(archive: Path, tmp_path: Path) -> None:
    second = tmp_path / "second"
    digest = build(second)
    assert (second / SUMS).read_bytes() == (archive / SUMS).read_bytes()
    assert digest == sha256((archive / SUMS).read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        build(second)


def extra(folder: Path) -> None:
    (folder / "other-1.0-py3-none-any.whl").write_bytes(b"")


def extra_with_sum(folder: Path) -> None:
    extra(folder)
    declare(folder)


def forged_with_sum(folder: Path) -> None:
    forge(contracts(folder))
    declare(folder)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda folder: contracts(folder).unlink(), "is missing"),
        (lambda folder: forge(contracts(folder)), "was changed"),
        (lambda folder: (folder / SBOM).write_text("{}"), "was changed"),
        (extra, "other-1.0-py3-none-any.whl is not declared"),
        (extra_with_sum, f"is not in {SBOM}"),
        (forged_with_sum, f"is not in {SBOM}"),
        (lambda folder: (folder / SUMS).write_text("../x\n"), "is damaged"),
        (lambda folder: (folder / SUMS).unlink(), "cannot be read"),
    ],
)
def test_changed_archive_is_refused(
    changed: Path, change: Callable[[Path], object], message: str
) -> None:
    change(changed)
    assert message in " ".join(verify(changed))
    assert wheel_archive.main(["verify", str(changed)]) == 1


@pytest.fixture
def lock() -> dict[str, Any]:
    return tomllib.loads((ROOT / "uv.lock").read_text("utf-8"))


def test_suppliers_of_the_lockfile_are_known(lock: dict[str, Any]) -> None:
    assert unknown_suppliers(lock) == []


@pytest.mark.parametrize(
    ("name", "change", "message"),
    [
        ("hatchling", {"source": {"registry": "https://example.org/simple"}}, "unknown supplier"),
        ("hatchling", {"source": {"git": "https://example.org/x"}}, "unknown supplier"),
        ("hatchling", {"wheels": [{"url": "https://example.org/x.whl"}]}, "unknown supplier"),
        (
            "bb-research-contracts",
            {"source": {"registry": wheel_archive.REGISTRY}},
            "does not come from this repository",
        ),
    ],
)
def test_unknown_supplier_is_refused(
    lock: dict[str, Any], name: str, change: dict[str, Any], message: str
) -> None:
    next(item for item in lock["package"] if item["name"] == name).update(change)
    (problem,) = unknown_suppliers(lock)
    assert problem.startswith(name)
    assert message in problem


def test_build_stops_before_an_unknown_supplier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = (ROOT / "uv.lock").read_text("utf-8")
    (tmp_path / "uv.lock").write_text(
        text.replace(wheel_archive.REGISTRY, "https://example.org/simple"), "utf-8"
    )
    monkeypatch.setattr(wheel_archive, "ROOT", tmp_path)
    monkeypatch.setattr(wheel_archive, "download", lambda url: pytest.fail("downloaded"))
    with pytest.raises(ValueError, match="hatchling comes from an unknown supplier"):
        build(tmp_path / "archive")
    assert not (tmp_path / "archive").exists()


def test_wrong_download_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wheel_archive, "download", lambda url: b"other content")
    with pytest.raises(ValueError, match="differs from the lockfile"):
        build(tmp_path / "archive")
    assert verify(tmp_path / "archive") != []


@pytest.mark.parametrize("arguments", [[], ["build"], ["publish", "x"]])
def test_wrong_arguments(arguments: list[str]) -> None:
    assert wheel_archive.main(arguments) == 2
