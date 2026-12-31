"""The drift report must name every deviation and must not change a repository."""

import ast
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from template_drift import CONFIG, ConfigError, Row, main, report, structure

TEMPLATE = "def draw(x):\n    return x\n"


def git(folder: Path, *arguments: str) -> str:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
    command = ["git", "-C", str(folder), *identity, "-c", "commit.gpgsign=false", *arguments]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def commit(root: Path, name: str, text: str, path: str = "a.py") -> None:
    folder = root / name
    if not folder.exists():
        folder.mkdir()
        git(folder, "init", "--quiet")
    (folder / path).write_bytes(text.encode())
    git(folder, "add", ".")
    git(folder, "commit", "--quiet", "-m", "test")


def rows(root: Path, **entry: Any) -> list[Row]:
    shared = {
        "name": "file",
        "template": "Template",
        "path": "a.py",
        "consumers": {"Consumer": "a.py"},
        **entry,
    }
    return list(report({"shared": [shared]}, root, "HEAD"))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    commit(tmp_path, "Template", TEMPLATE)
    return tmp_path


def test_identical_file(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE.replace("\n", "\r\n"))
    assert rows(root) == [Row("file", "Consumer", "identical")]


def test_changed_file(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE + "# more\n")
    assert rows(root)[0].status == "changed"


def test_missing_file(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE, path="b.py")
    assert rows(root)[0].status == "missing"


def test_repository_without_clone(root: Path) -> None:
    (root / "Consumer").mkdir()
    assert rows(root)[0].status == "unavailable"


def test_template_without_clone(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE)
    assert rows(root, template="Other")[0].status == "unavailable"


def test_uncommitted_changes_are_ignored(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE)
    (root / "Consumer" / "a.py").write_text("changed", encoding="utf-8")
    assert rows(root)[0].status == "identical"


def test_recorded_deviation(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE + "# more\n")
    mark = rows(root)[0].detail.partition("[")[2].partition("]")[0]
    deviations = {"Consumer": {"fingerprint": mark, "reason": "needs more"}}
    assert rows(root, deviations=deviations) == [Row("file", "Consumer", "recorded", "needs more")]

    commit(root, "Consumer", TEMPLATE + "# even more\n")
    row = rows(root, deviations=deviations)[0]
    assert row.status == "changed"
    assert "outdated" in row.detail


def test_change_of_the_template_reopens_a_deviation(root: Path) -> None:
    commit(root, "Consumer", TEMPLATE + "# more\n")
    mark = rows(root)[0].detail.partition("[")[2].partition("]")[0]
    commit(root, "Template", TEMPLATE + "# fixed\n")
    deviations = {"Consumer": {"fingerprint": mark, "reason": "needs more"}}
    assert rows(root, deviations=deviations)[0].status == "changed"


def test_structure_does_not_depend_on_the_python_version() -> None:
    assert structure(ast.parse("def draw(x):\n    return None\n").body[0]) == (
        "FunctionDef(name='draw', args=arguments(args=[arg(arg='x')]), "
        "body=[Return(value=Constant())])"
    )


def test_definitions_ignore_formatting_and_the_rest_of_the_file(root: Path) -> None:
    commit(root, "Consumer", "TITLE = 1\n\n\ndef _draw(\n    x,\n):\n    return x  # same\n")
    assert rows(root, definitions=["draw"])[0].status == "identical"


@pytest.mark.parametrize("text", ["def draw(x):\n    return -x\n", "x = 1\n", "def draw(:\n"])
def test_changed_definition(root: Path, text: str) -> None:
    commit(root, "Consumer", text)
    row = rows(root, definitions=["draw"])[0]
    assert row.status == "changed"
    assert row.detail.startswith("draw [")


def test_patterns_report_an_old_pin(root: Path) -> None:
    commit(root, "Template", "- uses: setup@22\n- run: uv run mypy\n")
    commit(root, "Consumer", "- uses: setup@11\n- run: uv run --frozen mypy\n")
    row = rows(root, patterns=[r"setup@\d+", "mypy"])[0]
    assert row.detail.startswith("setup@11, setup@22 [")


@pytest.mark.parametrize(
    "entry",
    [
        {"path": "b.py"},
        {"definitions": ["paint"]},
        {"patterns": ["paint"]},
        {"deviations": {"Other": {"fingerprint": "", "reason": ""}}},
    ],
)
def test_wrong_list_is_an_error(root: Path, entry: dict[str, Any]) -> None:
    with pytest.raises(ConfigError):
        rows(root, **entry)


def test_command_changes_no_file(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(root, "Consumer", TEMPLATE + "# more\n")
    config = root / "list.toml"
    text = '[[shared]]\nname = "f"\ntemplate = "Template"\npath = "a.py"\n'
    config.write_text(text + '[shared.consumers]\nConsumer = "a.py"\n', encoding="utf-8")
    before = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
    assert main(["--root", str(root), "--ref", "HEAD", "--config", str(config)]) == 0
    assert "Summary: 1 changed" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in root.rglob("*") if path.is_file()} == before

    config.write_text(config.read_text("utf-8").replace('path = "a.py"', 'path = "b.py"'), "utf-8")
    assert main(["--root", str(root), "--ref", "HEAD", "--config", str(config)]) == 2


def test_list_of_this_repository_is_readable(tmp_path: Path) -> None:
    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    found = list(report(config, tmp_path, "HEAD"))
    assert found
    assert {row.status for row in found} == {"unavailable"}
