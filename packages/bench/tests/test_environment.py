"""The software and the files of a run are described by their actual state."""

import platform
from collections.abc import Callable
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import pytest
from bb_bench import current_environment, digest_files
from bb_contracts import Reference

REF = Reference("test", 1)


def test_current_environment(tmp_path: Path) -> None:
    lockfile = tmp_path / "uv.lock"
    lockfile.write_bytes(b"locked")
    environment = current_environment(REF, lockfile)
    software = dict(environment.software)
    assert software["python"] == platform.python_version()
    assert software["pytest"] == version("pytest")
    assert software["bb-research-contracts"] == version("bb-research-contracts")
    assert environment.lock_digest.value == sha256(b"locked").hexdigest()
    lockfile.write_bytes(b"changed")
    assert current_environment(REF, lockfile).pin != environment.pin


def test_second_version_stops(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    info = tmp_path / "pytest-0.1.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: pytest\nVersion: 0.1\n")
    monkeypatch.syspath_prepend(tmp_path)
    with pytest.raises(ValueError, match="pytest is installed in two versions"):
        current_environment(REF, info / "METADATA")


@pytest.mark.parametrize(
    "change",
    [
        lambda root: (root / "a.txt").write_text("other"),
        lambda root: (root / "a.txt").rename(root / "c.txt"),
        lambda root: (root / "new.txt").write_text(""),
        lambda root: (root / "sub/b.txt").unlink(),
    ],
)
def test_digest_follows_names_and_contents(
    tmp_path: Path, change: Callable[[Path], object]
) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "sub/b.txt").write_text("b")
    before = digest_files(tmp_path)
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__/x.pyc").write_text("x")
    assert digest_files(tmp_path) == before
    change(tmp_path)
    assert digest_files(tmp_path) != before


def test_digest_of_a_file(tmp_path: Path) -> None:
    file = tmp_path / "weights.bin"
    file.write_bytes(b"1")
    assert digest_files(file) == digest_files(tmp_path)


def test_digest_needs_a_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no file"):
        digest_files(tmp_path)
