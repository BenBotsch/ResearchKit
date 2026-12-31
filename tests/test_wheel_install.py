"""Each package must work as a wheel, without the workspace around it."""

import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("contracts", "bench", "testkit")


def run(*command: str | Path, cwd: Path) -> str:
    """Run a command outside the workspace environment and return its output."""
    env = {k: v for k, v in os.environ.items() if k not in {"VIRTUAL_ENV", "PYTHONPATH"}}
    result = subprocess.run(
        [str(part) for part in command],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture(scope="session")
def uv() -> str:
    path = shutil.which("uv")
    assert path, "uv is required to build the wheels"
    return path


@pytest.fixture(scope="session")
def wheels(uv: str, tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("wheels")
    run(uv, "build", "--all-packages", "--wheel", "--out-dir", target, cwd=ROOT)
    assert len(list(target.glob("*.whl"))) == len(NAMES)
    return target


@pytest.mark.parametrize("name", NAMES)
def test_wheel_install_smoke(name: str, uv: str, wheels: Path, tmp_path: Path) -> None:
    venv = tmp_path / "venv"
    run(uv, "venv", "--no-project", "--python", "3.12", venv, cwd=tmp_path)
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    # Without an index, a dependency that is missing among the wheels fails the installation.
    # The cache of uv may still hold an older wheel with the same version and path.
    run(
        uv,
        "pip",
        "install",
        "--no-cache",
        "--no-index",
        "--find-links",
        wheels,
        "--prerelease",
        "allow",
        "--python",
        python,
        f"bb-research-{name}",
        cwd=tmp_path,
    )
    location = run(python, "-c", f"import bb_{name}; print(bb_{name}.__file__)", cwd=tmp_path)
    assert Path(location).resolve().is_relative_to(venv.resolve())
    assert (Path(location).parent / "py.typed").is_file()
    if name == "bench":
        # The command and its database schema belong to the wheel.
        command = python.with_name("research.exe" if os.name == "nt" else "research")
        study = ROOT / "examples/reference_experiment/study.json"
        lab = "examples.reference_experiment.lab:LAB"
        run(command, "run", study, "--lab", lab, "--offline", "--runs", tmp_path / "runs", cwd=ROOT)
        assert (tmp_path / "runs/research.sqlite3").is_file()


def test_testkit_contains_only_code(wheels: Path) -> None:
    """Test cases in a data file could be protected, and nobody would see them in a review."""
    (wheel,) = wheels.glob("bb_research_testkit-*.whl")
    names = zipfile.ZipFile(wheel).namelist()
    data = [name for name in names if ".dist-info/" not in name and not name.endswith(".py")]
    assert data == ["bb_testkit/py.typed"]
