"""A run keeps every planned case and gives a strategy neither labels nor a network."""

import asyncio
import json
import random
import socket
import urllib.request
from collections.abc import Callable
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from bb_bench import (
    Abstention,
    Answer,
    Case,
    Example,
    NetworkBlockedError,
    RunRecord,
    RunState,
    execute,
)
from bb_bench.isolation import network_blocked
from bb_contracts import (
    CaseId,
    Catalogue,
    Digest,
    Environment,
    EvidenceId,
    GroupId,
    Network,
    Prediction,
    Reference,
    Timestamp,
    import_bundle,
    resolve,
)

BUNDLE = import_bundle(
    (Path(__file__).resolve().parents[3] / "schemas/examples/bundle.json").read_text("utf-8")
)
SPLIT = dict(BUNDLE.splits)[Reference("paired-families", 1)]
ENVIRONMENT = Environment(Reference("test", 1), Digest("a" * 64), (("python", "3.12.0"),))
START = Timestamp.from_json("2026-12-31T10:00:00Z")
RECORDS: list[dict[str, object]] = [
    {"key": "b1", "family": "family-b", "at": "2022-01-01", "label": "secret-old"},
    {"key": "b2", "family": "family-b", "at": "2024-01-01", "label": "secret-new"},
    {"key": "c1", "family": "family-c", "at": "2024-05-01", "label": "secret-new"},
]


def case(record: dict[str, object]) -> Case:
    return Case.from_record(record, id_field="key", group_field="family", inputs=["at"])


CASES = [case(record) for record in RECORDS]
EXAMPLE = Example(
    case({"key": "a1", "family": "family-a", "at": "2021-01-01"}),
    "old",
)


class Fixed:
    """Strategy that runs one function per case."""

    def __init__(self, answer: Callable[[Any], object] = lambda data: Answer(data["at"])) -> None:
        self.answer = answer

    def predict(self, data: object, *, seed: int) -> Any:
        return self.answer(data)


def resolved(network: Network = Network.DISABLED) -> tuple[RunRecord, bytes]:
    catalogue = Catalogue(
        protocols=BUNDLE.protocols,
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    )
    plan = replace(BUNDLE.studies[0], network=network)
    study = resolve(plan, catalogue, ENVIRONMENT, use="evaluation")
    run = study.runs[0]
    return RunRecord.draft(run, "test", START), dict(study.configurations)[run.config_digest]


def start(root: Path, create: Callable[[], Any], cases: Any = CASES, **changes: Any) -> RunRecord:
    record, configuration = resolved()
    options = {
        "configuration": configuration,
        "split": SPLIT,
        "environment": ENVIRONMENT,
        "root": root,
        "clock": lambda: START,
    }
    return execute(changes.pop("record", record), create, cases, **{**options, **changes})


def predictions(root: Path, record: RunRecord) -> list[Prediction]:
    content = (root / str(record.run.id) / "predictions.jsonl").read_bytes()
    assert record.predictions_digest == Digest(sha256(content).hexdigest())
    return [Prediction.from_json(json.loads(line)) for line in content.splitlines()]


def reasons(root: Path, answer: Callable[[Any], object]) -> list[str | None]:
    return [item.reason_code for item in predictions(root, start(root, lambda: Fixed(answer)))]


def fail(error: BaseException) -> Callable[[Any], object]:
    def answer(data: Any) -> object:
        if data["at"] == "2024-01-01":
            raise error
        return Answer("new", 0.5, frozenset({EvidenceId("e1")}))

    return answer


def test_run_is_stored(tmp_path: Path) -> None:
    record = start(tmp_path, Fixed)
    folder = tmp_path / "lex-time-001.hybrid.s17.a1"
    assert {path.name for path in folder.iterdir()} == {
        "configuration.json",
        "predictions.jsonl",
        "run.json",
    }
    assert RunRecord.read(folder) == record
    assert (folder / "configuration.json").read_bytes() == resolved()[1]
    assert record.state is RunState.RUNNING
    assert [item.value for item in predictions(tmp_path, record)] == [r["at"] for r in RECORDS]


def test_failed_stays_in_denominator(tmp_path: Path) -> None:
    record = start(tmp_path, lambda: Fixed(fail(KeyError("text of a case"))))
    stored = predictions(tmp_path, record)
    assert [item.case_id.value for item in stored] == ["b1", "b2", "c1"]
    assert [item.status.value for item in stored] == ["ok", "failed", "ok"]
    assert stored[1].reason_code == "strategy_error"
    assert stored[0].confidence == 0.5
    assert stored[0].evidence_ids == {EvidenceId("e1")}


def test_abstention_is_no_failure(tmp_path: Path) -> None:
    record = start(tmp_path, lambda: Fixed(lambda _: Abstention("no_source")))
    assert {(p.status.value, p.reason_code) for p in predictions(tmp_path, record)} == {
        ("abstain", "no_source")
    }


class OutOfMemoryError(RuntimeError):
    """Error like the one of PyTorch, which is no MemoryError."""


def wrapped(cause: Exception) -> Exception:
    error = RuntimeError("wrapped")
    error.__cause__ = cause
    return error


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (MemoryError(), "resource_out_of_memory"),
        (OutOfMemoryError(), "resource_out_of_memory"),
        (wrapped(MemoryError()), "resource_out_of_memory"),
        (TimeoutError(), "resource_timeout"),
        (ValueError(), "strategy_error"),
        (SystemExit(1), "strategy_error"),
    ],
)
def test_failure_reason(tmp_path: Path, error: BaseException, reason: str) -> None:
    assert reasons(tmp_path, fail(error)) == [None, reason, None]


@pytest.mark.parametrize(
    "result",
    [
        None,
        "text",
        Answer(None),
        Answer(float("nan")),
        Answer({1, 2}),
        Answer("a", 2.0),
        Abstention(""),
    ],
)
def test_invalid_output(tmp_path: Path, result: object) -> None:
    assert set(reasons(tmp_path, lambda _: result)) == {"invalid_output"}


def test_labels_not_visible(tmp_path: Path) -> None:
    seen: list[object] = []

    class Spy:
        def fit(self, examples: Any, *, seed: int) -> None:
            seen.append([(example.case.input, example.label) for example in examples])

        def predict(self, data: object, *, seed: int) -> Answer:
            seen.append(data)
            return Answer(1)

    start(tmp_path, Spy, training=[EXAMPLE])
    assert seen == [[({"at": "2021-01-01"}, "old")], *({"at": r["at"]} for r in RECORDS)]
    assert "secret" not in repr(CASES)


def test_input_cannot_be_changed_for_the_next_run(tmp_path: Path) -> None:
    def answer(data: Any) -> Answer:
        data["at"] = "changed"
        return Answer(1)

    start(tmp_path, lambda: Fixed(answer))
    assert CASES[0].input == {"at": "2022-01-01"}


def test_failed_preparation_keeps_all_cases(tmp_path: Path) -> None:
    def create() -> Fixed:
        raise MemoryError

    record = start(tmp_path, create)
    assert (record.state, record.reason_code) == (RunState.FAILED, "resource_out_of_memory")
    assert {p.reason_code for p in predictions(tmp_path, record)} == {"resource_out_of_memory"}
    assert len(predictions(tmp_path, record)) == len(CASES)


def test_training_needs_a_fit_port(tmp_path: Path) -> None:
    assert start(tmp_path, Fixed, training=[EXAMPLE]).reason_code == "strategy_error"


def test_result_does_not_depend_on_the_order(tmp_path: Path) -> None:
    class Noise:
        def predict(self, data: object, *, seed: int) -> Answer:
            return Answer([seed, random.random()])

    first = start(tmp_path / "a", Noise)
    random.random()
    state = random.getstate()
    second = start(tmp_path / "b", Noise, cases=reversed(CASES))
    assert first == second
    assert random.getstate() == state
    values = [json.dumps(item.value) for item in predictions(tmp_path / "a", first)]
    assert len(set(values)) == len(CASES)

    record, configuration = resolved()
    other = replace(record, run=replace(record.run, seed=18))
    third = start(tmp_path / "c", Noise, record=other, configuration=configuration)
    assert third.predictions_digest != first.predictions_digest


def test_random_numbers_do_not_depend_on_other_cases(tmp_path: Path) -> None:
    def last_value(folder: str, draws: int) -> object:
        def answer(data: Any) -> Answer:
            for _ in range(draws if data["at"] == "2022-01-01" else 0):
                random.random()
            return Answer(random.random())

        record = start(tmp_path / folder, lambda: Fixed(answer))
        return predictions(tmp_path / folder, record)[-1].value

    assert last_value("a", 0) == last_value("b", 3)


def test_existing_folder_is_not_reused(tmp_path: Path) -> None:
    folder = tmp_path / str(resolved()[0].run.id)
    folder.mkdir()
    with pytest.raises(FileExistsError):
        start(tmp_path, Fixed)
    assert not list(folder.iterdir())


def test_network_is_blocked(tmp_path: Path) -> None:
    def answer(data: Any) -> object:
        urllib.request.urlopen("http://127.0.0.1:9/", timeout=1)
        return Answer(1)

    assert set(reasons(tmp_path, answer)) == {"network_blocked"}
    assert socket.getaddrinfo("127.0.0.1", 80)


def test_network_is_blocked_during_the_preparation(tmp_path: Path) -> None:
    def create() -> Fixed:
        socket.getaddrinfo("127.0.0.1", 80)
        return Fixed()

    assert start(tmp_path, create).reason_code == "network_blocked"


def test_network_can_be_enabled_by_the_study(tmp_path: Path) -> None:
    record, configuration = resolved(Network.ENABLED)
    allowed = start(
        tmp_path,
        lambda: Fixed(lambda _: Answer(len(socket.getaddrinfo("127.0.0.1", 80)) > 0)),
        record=record,
        configuration=configuration,
    )
    assert {item.value for item in predictions(tmp_path, allowed)} == {True}


@pytest.mark.parametrize("kind", [socket.SOCK_STREAM, socket.SOCK_DGRAM])
def test_blocked_socket_calls(kind: socket.SocketKind) -> None:
    with socket.socket(socket.AF_INET, kind) as client, network_blocked():
        with pytest.raises(NetworkBlockedError):
            client.connect(("127.0.0.1", 9))
        with pytest.raises(NetworkBlockedError):
            client.bind(("127.0.0.1", 0))
        with pytest.raises(NetworkBlockedError):
            client.sendto(b"x", ("127.0.0.1", 9))


@pytest.mark.skipif(not hasattr(socket, "AF_UNIX"), reason="needs Unix sockets")
def test_local_sockets_stay_usable(tmp_path: Path) -> None:
    with socket.socket(socket.AF_UNIX) as server, network_blocked():
        server.bind(str(tmp_path / "s"))
        asyncio.run(asyncio.sleep(0))


def test_cancelled_run(tmp_path: Path) -> None:
    with pytest.raises(KeyboardInterrupt):
        start(tmp_path, lambda: Fixed(fail(KeyboardInterrupt())))
    folder = tmp_path / str(resolved()[0].run.id)
    assert RunRecord.read(folder).state is RunState.CANCELLED
    assert not (folder / "predictions.jsonl").exists()


def test_retry_is_new_attempt(tmp_path: Path) -> None:
    def create() -> Fixed:
        raise ValueError

    failed = start(tmp_path, create)
    before = (tmp_path / str(failed.run.id) / "run.json").read_bytes()
    with pytest.raises(FileExistsError):
        start(tmp_path, Fixed)

    second = start(tmp_path, Fixed, record=failed.retry(START))
    assert second.run.id.value == "lex-time-001.hybrid.s17.a2"
    assert second.parent_run_id == failed.run.id
    assert second.run.fingerprint == failed.run.fingerprint
    assert len(predictions(tmp_path, second)) == len(CASES)
    assert (tmp_path / str(failed.run.id) / "run.json").read_bytes() == before


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"cases": []}, "exactly the partition"),
        ({"cases": CASES[:2]}, "family-c"),
        ({"cases": [*CASES, EXAMPLE.case]}, "family-a"),
        ({"cases": [*CASES, CASES[0]]}, "appears twice"),
        ({"training": [replace(EXAMPLE, case=CASES[0])]}, "appears twice"),
        (
            {"training": [Example(replace(CASES[0], id=CaseId("b9")), "x")]},
            "does not belong to another partition",
        ),
        (
            {
                "training": [
                    Example(replace(CASES[0], id=CaseId("d1"), group=GroupId("family-d")), "x")
                ]
            },
            "does not belong to another partition",
        ),
        ({"configuration": b"{}"}, "configuration"),
        ({"split": replace(SPLIT, seed=18)}, "split does not match"),
        (
            {"environment": replace(ENVIRONMENT, software=(("python", "3.13.0"),))},
            "installed software",
        ),
        ({"record": replace(resolved()[0], partition="other")}, "no partition"),
        ({"record": resolved()[0].advance(RunState.VALIDATED, START)}, "already validated"),
    ],
)
def test_wrong_input_writes_nothing(tmp_path: Path, changes: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        start(tmp_path / "runs", Fixed, **changes)
    assert not (tmp_path / "runs").exists()


@pytest.mark.parametrize("inputs", [[], ["missing"]])
def test_record_needs_its_input_fields(inputs: list[str]) -> None:
    with pytest.raises(ValueError, match="input fields"):
        Case.from_record(RECORDS[0], id_field="key", group_field="family", inputs=inputs)


def test_case_needs_canonical_input() -> None:
    with pytest.raises(ValueError, match="canonical"):
        replace(CASES[0], input_json='{"b": 1}')


def test_log_contains_no_text_of_a_case(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO")
    start(tmp_path, lambda: Fixed(fail(KeyError("text of a case"))))
    assert "KeyError" in caplog.text
    assert "text of a case" not in caplog.text
