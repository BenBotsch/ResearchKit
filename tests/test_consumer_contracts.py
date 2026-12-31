"""A consumer outside the repository runs the contract tests with one import."""

import subprocess
import sys
from pathlib import Path

import pytest
from bb_contracts import Reference
from bb_testkit import LabContract, StrategyContract

from examples.reference_experiment.lab import HERE, LAB

CONSUMER = """
from bb_testkit import StrategyContract


class Strategy:
    calls = 0

    def predict(self, data, *, seed):
        from bb_bench import Answer

        self.calls += 1
        return Answer({answer})


class TestStrategy(StrategyContract):
    inputs = ["one", "two"]

    def factory(self):
        return Strategy
"""


class TestReferenceLab(LabContract):
    """The lab of the repository fulfils its own contract."""

    lab = LAB
    study = HERE / "study.json"


class TestReferenceStrategy(StrategyContract):
    """The adapter of the reference experiment fulfils the contract of a strategy."""

    inputs = ({"at": "2024-06-01"}, {"at": "1900-01-01"})

    def factory(self):
        """Return the factory of the first method."""
        return LAB.strategy({"retriever": LAB.catalogue.components[Reference("latest", 1)]}, {})


@pytest.mark.parametrize(
    ("answer", "code", "summary"),
    [("data", 0, "4 passed"), ("self.calls", 1, "1 failed, 3 passed")],
)
def test_consumer_contract_smoke(tmp_path: Path, answer: str, code: int, summary: str) -> None:
    file = tmp_path / "test_consumer.py"
    file.write_text(CONSUMER.format(answer=answer), "utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", file],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=100,
    )
    assert result.returncode == code, result.stdout
    assert summary in result.stdout
