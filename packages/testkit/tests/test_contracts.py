"""The contract tests accept a correct consumer and name the defect of a broken one."""

import random
import socket
import unittest
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from bb_bench import Abstention, Answer, Grader, Lab, Label
from bb_contracts import (
    Catalogue,
    Reference,
    canonical_json,
    import_bundle,
)
from bb_testkit import (
    Fault,
    Faulty,
    LabContract,
    StrategyContract,
    damage_file,
    grouped_questions,
)

DATA = grouped_questions()
DATASET = Reference(str(DATA.dataset.id), 1)
SPLIT = Reference(str(DATA.split.id), 1)
SECRET = "text-of-a-case"


class Sound:
    def __init__(self) -> None:
        self.offset = 0

    def fit(self, examples: Any, *, seed: int) -> None:
        self.offset = len(examples)

    def predict(self, data: Any, *, seed: int) -> Any:
        if data == "unknown":
            return Abstention("unknown_input")
        return Answer([self.offset, random.random(), seed])


class Counting(Sound):
    def predict(self, data: Any, *, seed: int) -> Any:
        self.offset += 1
        return Answer(self.offset)


class Unseeded(Sound):
    def predict(self, data: Any, *, seed: int) -> Any:
        return Answer(random.SystemRandom().random())


class Online(Sound):
    def predict(self, data: Any, *, seed: int) -> Any:
        socket.create_connection(("127.0.0.1", 9), timeout=1)
        return Answer(1)


class TestSound(StrategyContract):
    """The way a consumer uses the contract."""

    inputs = ("first", "second", "unknown")
    training = DATA.training

    def factory(self) -> Callable[[], Any]:
        return Sound


def strategy_contract(create: Callable[[], Any], inputs: Any = (SECRET, 2, 3)) -> StrategyContract:
    contract = StrategyContract()
    contract.inputs = inputs
    contract.factory = lambda: create  # type: ignore[method-assign]
    return contract


def test_failed_strategy_is_named_without_its_input() -> None:
    contract = strategy_contract(partial(Faulty, Sound, Fault.INVALID_OUTPUT, [SECRET]))
    with pytest.raises(AssertionError, match=r"input-0.*invalid_output") as error:
        contract.test_every_input_leads_to_a_valid_result()
    assert SECRET not in str(error.value)
    assert "input-1" not in str(error.value)


def test_network_access_is_a_failure() -> None:
    with pytest.raises(AssertionError, match="network"):
        strategy_contract(Online).test_every_input_leads_to_a_valid_result()


def test_dependence_on_the_order_is_found() -> None:
    contract = strategy_contract(Counting)
    contract.test_same_seed_leads_to_the_same_result()
    with pytest.raises(AssertionError, match="another order"):
        contract.test_order_of_the_cases_does_not_matter()


def test_ignored_seed_is_found() -> None:
    with pytest.raises(AssertionError, match="second run"):
        strategy_contract(Unseeded).test_same_seed_leads_to_the_same_result()


def test_local_factory_is_found() -> None:
    with pytest.raises(ValueError, match="importable"):
        strategy_contract(lambda: Sound()).test_factory_is_importable()  # noqa: PLW0108


def test_failed_preparation_is_found() -> None:
    def broken() -> Any:
        raise RuntimeError(SECRET)

    with pytest.raises(AssertionError, match="could not be prepared: strategy_error"):
        strategy_contract(broken).test_every_input_leads_to_a_valid_result()


def test_contract_without_inputs_is_not_empty() -> None:
    with pytest.raises(AssertionError, match="set inputs"):
        strategy_contract(Sound, ()).test_every_input_leads_to_a_valid_result()
    with pytest.raises(NotImplementedError, match="factory"):
        StrategyContract().test_factory_is_importable()


def test_contract_keeps_the_random_state() -> None:
    before = random.getstate()
    strategy_contract(Sound).test_same_seed_leads_to_the_same_result()
    assert random.getstate() == before


@pytest.fixture
def contract(tmp_path: Path) -> LabContract:
    """Return the contract for a correct lab that uses the mini dataset."""
    bundle = import_bundle(
        (Path(__file__).resolve().parents[3] / "schemas/examples/bundle.json").read_bytes()
    )
    plan = replace(bundle.studies[0], dataset=DATASET, split=SPLIT, resampling_unit="group")
    metric = bundle.protocols[0].metric_specs[0].ref
    lockfile = tmp_path / "lockfile"
    lockfile.write_text("constructed", "utf-8")
    result = LabContract()
    result.study = tmp_path / "study.json"
    result.study.write_bytes(canonical_json(plan.to_json()))
    result.lab = Lab(
        catalogue=Catalogue(
            protocols=bundle.protocols,
            components=bundle.components,
            datasets={DATASET: DATA.dataset},
            splits={SPLIT: DATA.split},
        ),
        files={DATASET: DATA.write(tmp_path)},
        environment=Reference("test", 1),
        lockfile=lockfile,
        partition="test",
        cases=lambda: DATA.cases,
        labels=lambda: DATA.labels,
        training=lambda: DATA.training,
        graders={metric: Grader(lambda answer, label: float(answer == label), missing=0)},
        strategy=lambda components, settings: Sound,
    )
    return result


def checks(contract: LabContract) -> dict[str, str]:
    """Run all tests of the contract and return the messages of the failed ones."""
    failed = {}
    for name in dir(contract):
        if name.startswith("test_"):
            try:
                getattr(contract, name)()
            except (AssertionError, ValueError) as error:
                failed[name.removeprefix("test_")] = str(error)
    return failed


def test_correct_lab_passes(contract: LabContract) -> None:
    assert checks(contract) == {}


CHANGES: list[tuple[str, dict[str, Any], str]] = [
    ("cases_cover_the_partition", {"cases": lambda: DATA.cases[2:]}, "sum-2-3"),
    ("cases_cover_the_partition", {"cases": lambda: (*DATA.cases, DATA.cases[0])}, "sum-2-3-a"),
    ("labels_belong_to_the_cases", {"labels": lambda: DATA.labels[1:]}, "sum-2-3-a"),
    ("labels_belong_to_the_cases", {"labels": lambda: (*DATA.labels, DATA.labels[0])}, "twice"),
    (
        "labels_belong_to_the_cases",
        {
            "labels": lambda: (
                Label(DATA.labels[0].case, DATA.labels[-1].group, 5),
                *DATA.labels[1:],
            )
        },
        "sum-2-3-a",
    ),
    (
        "training_uses_other_partitions",
        {"training": lambda: [replace(DATA.training[0], case=DATA.cases[0])]},
        "sum-2-3",
    ),
    ("every_metric_has_a_grader", {"graders": {}}, "applicable_version_accuracy@1"),
    (
        "strategies_are_importable",
        {"strategy": lambda components, settings: partial(Faulty, lambda *_: Sound(), Fault.ERROR)},
        "importable",
    ),
]


@pytest.mark.parametrize(("name", "change", "message"), CHANGES)
def test_defect_of_a_lab_is_found(
    contract: LabContract, name: str, change: dict[str, Any], message: str
) -> None:
    contract.lab = replace(contract.lab, **change)
    failed = checks(contract)
    assert message in failed[name]
    assert "What is" not in str(failed)


def test_changed_data_is_found(contract: LabContract) -> None:
    damage_file(contract.lab.files[DATASET])
    assert checks(contract).keys() == {"study_can_run"}


def test_contract_works_with_unittest() -> None:
    case = type("Case", (TestSound, unittest.TestCase), {})
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(case).run(result)
    assert (result.testsRun, result.wasSuccessful()) == (4, True)
