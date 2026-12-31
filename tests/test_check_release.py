"""The release check must stop every inconsistent release."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_release import RELEASED, check_release


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for name in RELEASED:
        (tmp_path / "packages" / name).mkdir(parents=True)
        (tmp_path / "packages" / name / "pyproject.toml").write_text(
            f'[project]\nname = "{name}"\nversion = "0.1.0"\ndependencies = ["a>=0.1.0,<0.2"]\n',
            encoding="utf-8",
        )
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0 (2026-12-31)\n", "utf-8")
    return tmp_path


def replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_consistent_release(root: Path) -> None:
    assert check_release(root, "v0.1.0") == []


@pytest.mark.parametrize("tag", ["", "0.1.0", "v0.1", "v0.1.0.dev0", "v0.1.0\n"])
def test_malformed_tag(root: Path, tag: str) -> None:
    assert "does not have the form" in check_release(root, tag)[0]


def test_other_version(root: Path) -> None:
    assert len(check_release(root, "v0.2.0")) == len(RELEASED) + 1


def test_development_dependency(root: Path) -> None:
    replace(root / "packages/bench/pyproject.toml", "a>=0.1.0", "a>=0.1.0.dev0")
    assert check_release(root, "v0.1.0") == [
        "bench depends on a development version: a>=0.1.0.dev0,<0.2"
    ]


def test_undated_changelog(root: Path) -> None:
    replace(root / "CHANGELOG.md", " (2026-12-31)", "")
    assert check_release(root, "v0.1.0") == ["CHANGELOG.md has no dated section for 0.1.0"]
