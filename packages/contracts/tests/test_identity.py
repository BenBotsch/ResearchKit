import pytest
from bb_contracts import CaseId, Digest, Reference, RunId


@pytest.mark.parametrize("text", ["a1", "lex-time-001", "lex.temporal", "case_family", "a" * 128])
def test_valid_identifiers(text: str) -> None:
    assert str(RunId(text)) == text


@pytest.mark.parametrize(
    "text", ["", "A", "a b", "a/b", "..", "-a", "a-", "a@1", "a\n", "ä", "a" * 129, None, 1]
)
def test_invalid_identifiers(text: object) -> None:
    with pytest.raises(ValueError, match="invalid RunId"):
        RunId(text)  # type: ignore[arg-type]


def test_kinds_of_identifiers_are_not_interchangeable() -> None:
    assert RunId("a") == RunId("a")
    assert RunId("a") != CaseId("a")
    assert len({RunId("a"), RunId("a"), CaseId("a")}) == 2


def test_identifiers_are_immutable() -> None:
    with pytest.raises(AttributeError):
        RunId("a").value = "b"  # type: ignore[misc]


@pytest.mark.parametrize("text", ["0" * 63, "0" * 65, "A" * 64, "g" * 64])
def test_invalid_digests(text: str) -> None:
    with pytest.raises(ValueError, match="invalid Digest"):
        Digest(text)


def test_reference_round_trip() -> None:
    reference = Reference.parse("applicable_version_accuracy@12")
    assert reference == Reference("applicable_version_accuracy", 12)
    assert str(reference) == "applicable_version_accuracy@12"
    large = Reference("rrf", 10**12)
    assert Reference.parse(str(large)) == large


@pytest.mark.parametrize("text", ["rrf", "rrf@", "@1", "rrf@0", "rrf@01", "rrf@1.0", "a@b@1"])
def test_invalid_references(text: str) -> None:
    with pytest.raises(ValueError, match="invalid reference"):
        Reference.parse(text)


@pytest.mark.parametrize("version", [0, -1, True, 1.0])
def test_invalid_reference_versions(version: int) -> None:
    with pytest.raises(ValueError, match="version"):
        Reference("rrf", version)
