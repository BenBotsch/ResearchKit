"""The command line reproduces the reference experiment and reports every obstacle."""

import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples/reference_experiment"
STUDY = EXAMPLE / "study.json"
LAB = "examples.reference_experiment.lab:LAB"
LATEST = "reference-experiment.latest.s17.a1"
TEMPORAL = "reference-experiment.temporal.s17.a1"

type Research = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture
def research(tmp_path: Path) -> Research:
    """Call the installed command in the root of the repository."""
    command = Path(sys.executable).with_name("research.exe" if os.name == "nt" else "research")

    def call(name: str, *arguments: str | Path, **variables: str):
        folder = [] if name == "validate" else ["--runs", tmp_path / "runs"]
        return subprocess.run(
            [str(part) for part in (command, name, *arguments, *folder)],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": str(ROOT / "tests/cli_labs"), **variables},
            capture_output=True,
            text=True,
            check=False,
            timeout=100,
        )

    return call


def study(folder: Path, **changes: object) -> Path:
    path = folder / "study.json"
    path.write_text(json.dumps({**json.loads(STUDY.read_text("utf-8")), **changes}), "utf-8")
    return path


def rows(folder: Path, query: str) -> list[tuple[object, ...]]:
    with closing(sqlite3.connect(folder / "runs/research.sqlite3")) as connection:
        return connection.execute(query).fetchall()


def test_cli_reference_experiment(research: Research, tmp_path: Path) -> None:
    run = research("run", STUDY, "--lab", LAB, "--offline")
    assert run.returncode == 0, run.stderr
    assert run.stdout.splitlines() == [
        f"{LATEST} scored coverage@1=1.0 hit_rate@1=0.5",
        f"{TEMPORAL} scored coverage@1=1.0 hit_rate@1=1.0",
    ]
    out = tmp_path / "report"
    comparison = research("compare", LATEST, TEMPORAL, "--seed", "17", "--out", out)
    assert comparison.returncode == 0, comparison.stderr

    result = json.loads((out / "comparison.json").read_text("utf-8"))
    demo = json.loads(
        subprocess.run(
            [sys.executable, EXAMPLE / "demo.py"], capture_output=True, text=True, check=True
        ).stdout
    )
    assert result["difference"] == demo["macro_delta"] == 0.5
    assert [result["lower"], result["upper"]] == demo["bootstrap95"]
    assert result["groups"] == demo["groups"] == 3
    for side, name in (("baseline", "latest"), ("candidate", "temporal")):
        assert result[side]["score"] == demo[name]["hit_rate"]
        assert result[side]["coverage"] == demo[name]["coverage"]
    report = (out / "report.md").read_text("utf-8")
    assert "The difference is 0.5." in report
    assert "does not favour either run" in report
    assert "2024-01-01" not in report
    assert rows(tmp_path, "SELECT count(*), count(value_json) FROM predictions") == [(8, 8)]


def test_repeated_command_keeps_finished_runs(research: Research, tmp_path: Path) -> None:
    first = research("run", STUDY, "--lab", LAB)
    record = tmp_path / "runs" / LATEST / "run.json"
    before = record.read_bytes()
    second = research("run", STUDY, "--lab", LAB)
    assert (second.returncode, second.stdout) == (0, first.stdout)
    assert record.read_bytes() == before


def test_incompatible_protocols(research: Research, tmp_path: Path) -> None:
    lab = "cli_labs:OTHER_PROTOCOL"
    other = study(tmp_path, study_id="other", protocol="reference.temporal@2")
    assert research("run", STUDY, "--lab", lab).returncode == 0
    assert research("run", other, "--lab", lab).returncode == 0
    out = tmp_path / "report"
    result = research("compare", LATEST, "other.temporal.s17.a1", "--out", out)
    assert result.returncode == 3
    assert result.stderr.splitlines() == [
        "the runs cannot be compared",
        "- the protocol_ref differs",
    ]
    assert not out.exists()


def test_failed_rows_have_a_reason(research: Research, tmp_path: Path) -> None:
    result = research("run", STUDY, "--lab", "cli_labs:UNSTABLE")
    assert result.returncode == 0, result.stderr
    assert "coverage@1=0.5" in result.stdout
    query = "SELECT status, reason_code, count(*) FROM predictions GROUP BY 1, 2 ORDER BY 1"
    assert rows(tmp_path, query) == [
        ("abstain", "not_sure", 2),
        ("failed", "strategy_error", 2),
        ("ok", None, 4),
    ]
    out = tmp_path / "report"
    assert research("compare", LATEST, TEMPORAL, "--out", out).returncode == 0
    report = (out / "report.md").read_text("utf-8")
    assert "| failed, strategy_error | 1 | 1 |" in report
    assert "| abstain, not_sure | 1 | 1 |" in report


def test_failed_run_is_repeated_on_request(research: Research, tmp_path: Path) -> None:
    lab = ("--lab", "cli_labs:REPAIRED")
    failed = research("run", STUDY, *lab)
    assert failed.returncode == 1
    assert f"{LATEST} failed strategy_error" in failed.stdout
    kept = research("run", STUDY, *lab, REPAIRED="1")
    assert (kept.returncode, kept.stdout) == (1, failed.stdout)
    repeated = research("run", STUDY, *lab, "--retry", REPAIRED="1")
    assert repeated.returncode == 0, repeated.stderr
    retry = LATEST.replace(".a1", ".a2")
    assert f"{retry} scored" in repeated.stdout
    record = json.loads((tmp_path / "runs" / retry / "run.json").read_text("utf-8"))
    assert record["parent_run_id"] == LATEST
    query = "SELECT attempt, state, count(*) FROM runs GROUP BY 1, 2 ORDER BY 1"
    assert rows(tmp_path, query) == [(1, "failed", 2), (2, "scored", 2)]


def test_run_is_scored_after_a_corrected_grader(research: Research, tmp_path: Path) -> None:
    lab = ("--lab", "cli_labs:GRADER")
    broken = research("run", STUDY, *lab)
    assert broken.returncode == 1
    assert "could not grade" in broken.stderr
    predictions = tmp_path / "runs" / LATEST / "predictions.jsonl"
    before = predictions.stat().st_mtime_ns
    fixed = research("run", STUDY, *lab, REPAIRED="1")
    assert fixed.returncode == 0, fixed.stderr
    assert predictions.stat().st_mtime_ns == before


def test_other_content_under_the_same_name_is_refused(research: Research) -> None:
    assert research("run", STUDY, "--lab", LAB).returncode == 0
    result = research("run", STUDY, "--lab", "cli_labs:OTHER_SOFTWARE")
    assert result.returncode == 1
    assert "was executed with another content" in result.stderr


def test_interrupted_run_is_not_overwritten(research: Research, tmp_path: Path) -> None:
    assert research("run", STUDY, "--lab", LAB).returncode == 0
    path = tmp_path / "runs" / TEMPORAL / "run.json"
    record = json.loads(path.read_text("utf-8"))
    record.update(state="running", predictions_digest=None, grades_digest=None)
    record["history"].pop()
    path.write_text(json.dumps(record), "utf-8")
    result = research("run", STUDY, "--lab", LAB, "--retry")
    assert result.returncode == 1
    assert "is in progress or was interrupted" in result.stderr


@pytest.mark.parametrize(
    ("lab", "changes", "message"),
    [
        (LAB, {"network": "enabled"}, "cannot run offline"),
        (LAB, {"split": "unknown@1"}, "unresolved references: split unknown@1"),
        ("cli_labs:CHANGED_DATA", {}, "do not match the digests of constructed-versions@1"),
        ("cli_labs:NO_FILES", {}, "names no files for constructed-versions@1"),
        ("cli_labs:NOT_A_LAB", {}, "is not a Lab"),
        ("cli_labs", {}, "does not have the form module:NAME"),
        ("missing_lab:LAB", {}, "No module named 'missing_lab'"),
    ],
)
def test_study_is_refused_before_a_run(
    research: Research, tmp_path: Path, lab: str, changes: dict[str, object], message: str
) -> None:
    result = research("run", study(tmp_path, **changes), "--lab", lab, "--offline")
    assert result.returncode == 1
    assert result.stderr.startswith("error: ")
    assert message in result.stderr
    assert not (tmp_path / "runs").exists()


def test_validate_shows_the_planned_runs(research: Research, tmp_path: Path) -> None:
    form = research("validate", STUDY)
    assert form.returncode == 0
    assert "need --lab" in form.stdout
    full = research("validate", STUDY, "--lab", LAB)
    assert full.returncode == 0, full.stderr
    assert full.stdout.splitlines()[1:] == [LATEST, TEMPORAL]
    double = tmp_path / "double.json"
    double.write_text('{"network": "disabled", "network": "enabled"}', "utf-8")
    refused = research("validate", double)
    assert refused.returncode == 1
    assert "contains a name twice" in refused.stderr


def test_compare_refuses_unknown_and_changed_runs(research: Research, tmp_path: Path) -> None:
    assert research("run", STUDY, "--lab", LAB).returncode == 0
    for name, message in (("missing.x.s1.a1", "contains no run"), ("../runs", "invalid")):
        result = research("compare", LATEST, name)
        assert result.returncode == 1
        assert message in result.stderr
    existing = research("compare", LATEST, TEMPORAL, "--out", tmp_path)
    assert existing.returncode == 1
    assert "already exists" in existing.stderr
    configuration = tmp_path / "runs" / LATEST / "configuration.json"
    configuration.write_bytes(configuration.read_bytes() + b" ")
    changed = research("compare", LATEST, TEMPORAL, "--out", tmp_path / "report")
    assert changed.returncode == 1
    assert "was changed" in changed.stderr


def test_compare_asks_for_one_of_several_metrics(research: Research, tmp_path: Path) -> None:
    result = research("run", STUDY, "--lab", "cli_labs:TWO_METRICS")
    assert result.returncode == 0, result.stderr
    out = tmp_path / "report"
    open_choice = research("compare", LATEST, TEMPORAL, "--out", out)
    assert open_choice.returncode == 1
    assert "choose one --metric of" in open_choice.stderr
    assert not out.exists()
    chosen = research("compare", LATEST, TEMPORAL, "--metric", "hits@1", "--out", out)
    assert chosen.returncode == 0, chosen.stderr
    assert "The metric is hits@1" in (out / "report.md").read_text("utf-8")
