"""Contract tests that a consumer inherits.

The classes need no test framework. pytest collects the methods of a subclass whose name
starts with `Test`, and `unittest` does so if the subclass also inherits from `TestCase`.
Messages name cases by number or ID and never contain inputs or labels.
"""

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from bb_bench import Case, Example, Lab, Strategy
from bb_bench.isolation import network_blocked, random_state_restored
from bb_bench.scorer import check_graders, known_aggregations
from bb_bench.strategy import FailureReason, predict_case, prepare
from bb_bench.worker import pack
from bb_bench.workflow import check_study, evaluated_groups, read_plan, strategy_factory
from bb_contracts import (
    CaseId,
    GroupId,
    Prediction,
    PredictionStatus,
    Protocol,
    RunId,
    SplitManifest,
    StudyPlan,
    canonical_json,
)

_RUN = RunId("contract")


class StrategyContract:
    """Expectations of the runner of a strategy.

    A subclass sets `inputs` and defines `factory`. The strategy runs in the process of the
    tests with a blocked network.

    Attributes:
        inputs: Inputs as they appear in a case. The strategy has to answer or abstain.
        training: Labelled cases for a strategy that learns first.
        seed: Seed of the run.
    """

    inputs: Sequence[object] = ()
    training: Sequence[Example] = ()
    seed: int = 17

    def factory(self) -> Callable[[], Strategy]:
        """Return what creates the strategy, for example its class."""
        raise NotImplementedError("the subclass has to define factory")

    def test_factory_is_importable(self) -> None:
        """A run with time limits starts the strategy in its own process."""
        pack(self.factory(), self.training, None)

    def test_every_input_leads_to_a_valid_result(self) -> None:
        """The strategy answers or abstains without an error and without the network."""
        failed = {
            str(case): item.reason_code
            for case, item in self._answers().items()
            if item.status is PredictionStatus.FAILED
        }
        _check(not failed, f"the strategy failed: {failed}")

    def test_same_seed_leads_to_the_same_result(self) -> None:
        """A second run with the same seed repeats every result."""
        self._compare(self._answers(), "a second run")

    def test_order_of_the_cases_does_not_matter(self) -> None:
        """A result does not depend on the cases before it."""
        self._compare(self._answers(backwards=True), "another order")

    def _compare(self, second: dict[CaseId, Prediction], change: str) -> None:
        first = self._answers()
        changed = [str(case) for case, item in first.items() if second[case] != item]
        _check(not changed, f"{change} changes the results of {changed}")

    def _answers(self, *, backwards: bool = False) -> dict[CaseId, Prediction]:
        """Answer all inputs with a new strategy."""
        _check(bool(self.inputs), "the subclass has to set inputs")
        cases = [
            Case(CaseId(f"input-{number}"), GroupId("contract"), canonical_json(item).decode())
            for number, item in enumerate(self.inputs)
        ]
        with random_state_restored(), network_blocked():
            strategy = prepare(_RUN, self.factory(), self.training, self.seed)
            if isinstance(strategy, FailureReason):
                raise AssertionError(f"the strategy could not be prepared: {strategy}")
            return {
                case.id: predict_case(_RUN, strategy, case, self.seed)
                for case in (reversed(cases) if backwards else cases)
            }


class LabContract:
    """Expectations of the command `research` of a lab and one of its studies.

    A subclass sets `lab` and `study`. The tests read the labels, so a protected holdout does
    not belong here.

    Attributes:
        lab: Lab as named on the command line.
        study: File of a study that the lab can run.
    """

    lab: Lab
    study: Path

    def test_study_can_run(self) -> None:
        """All references are known, and the files match their digests."""
        check_study(self._plan(), self.lab)

    def test_cases_cover_the_partition(self) -> None:
        """Every evaluated group has a case, and no case appears twice."""
        cases = self._cases()
        _check_unique((case.id for case in cases), "cases")
        missing = sorted(str(group) for group in self._groups() - {case.group for case in cases})
        _check(not missing, f"no case for the groups {missing}")

    def test_labels_belong_to_the_cases(self) -> None:
        """Every evaluated case has one label with the same group."""
        labels = [label for label in self.lab.labels() if label.group in self._groups()]
        _check_unique((label.case for label in labels), "labels")
        different = {(case.id, case.group) for case in self._cases()} ^ {
            (label.case, label.group) for label in labels
        }
        names = sorted({str(case) for case, _ in different})
        _check(not names, f"cases and labels differ for {names}")

    def test_training_uses_other_partitions(self) -> None:
        """No evaluated group and no unknown group is used for the training."""
        others = {
            group
            for partition in self._split().partitions
            if partition.name != self.lab.partition
            for group in partition.groups
        }
        used = {example.case.group for example in self.lab.training()}
        wrong = sorted(str(group) for group in used - others)
        _check(not wrong, f"the training uses the groups {wrong}")

    def test_every_metric_has_a_grader(self) -> None:
        """The graders fit the definitions of the metrics in the protocol."""
        protocol = self._protocol()
        metrics = {metric.ref for metric in protocol.metric_specs}
        missing = sorted(str(metric) for metric in metrics - self.lab.graders.keys())
        _check(not missing, f"no grader for {missing}")
        graders = {metric: self.lab.graders[metric] for metric in metrics}
        check_graders(protocol, graders, known_aggregations(self.lab.aggregations))

    def test_strategies_are_importable(self) -> None:
        """The process of a run can create the strategy of every variant."""
        plan, training = self._plan(), list(self.lab.training())
        for variant in plan.variants:
            pack(strategy_factory(plan, variant, self.lab), training, None)

    def _plan(self) -> StudyPlan:
        return read_plan(self.study)

    def _protocol(self) -> Protocol:
        return self.lab.catalogue.protocols[self._plan().protocol]

    def _split(self) -> SplitManifest:
        return self.lab.catalogue.splits[self._plan().split]

    def _groups(self) -> frozenset[GroupId]:
        return evaluated_groups(self._split(), self.lab.partition)

    def _cases(self) -> list[Case]:
        return [case for case in self.lab.cases() if case.group in self._groups()]


def _check_unique(cases: Iterable[CaseId], name: str) -> None:
    repeated = sorted(str(case) for case, count in Counter(cases).items() if count > 1)
    _check(not repeated, f"{name} appear twice: {repeated}")


def _check(condition: bool, message: str) -> None:
    # An `assert` would disappear with `python -O`.
    if not condition:
        raise AssertionError(message)
