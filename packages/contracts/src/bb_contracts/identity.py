"""Identifiers, versioned references and digests."""

import re
from dataclasses import dataclass
from typing import ClassVar, Self

_NAME = r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
_MAX_LENGTH = 128


@dataclass(frozen=True, slots=True)
class _Text:
    """Text with a fixed pattern. Two kinds with the same text are never equal."""

    value: str

    _pattern: ClassVar[re.Pattern[str]] = re.compile(_NAME)

    def __post_init__(self) -> None:
        if (
            not isinstance(self.value, str)
            or len(self.value) > _MAX_LENGTH
            or not self._pattern.fullmatch(self.value)
        ):
            raise ValueError(f"invalid {type(self).__name__}: {self.value!r}")

    def __str__(self) -> str:
        return self.value


class Digest(_Text):
    """SHA-256 digest as 64 lowercase hexadecimal digits."""

    __slots__ = ()
    _pattern = re.compile(r"[0-9a-f]{64}")


class DatasetId(_Text):
    """Identifies a dataset."""

    __slots__ = ()


class SplitId(_Text):
    """Identifies a split of a dataset."""

    __slots__ = ()


class ComponentId(_Text):
    """Identifies a component such as a model, an index or a simulator."""

    __slots__ = ()


class ProtocolId(_Text):
    """Identifies a protocol."""

    __slots__ = ()


class StudyId(_Text):
    """Identifies a study."""

    __slots__ = ()


class RunId(_Text):
    """Identifies one execution. The digest of a run identifies its content."""

    __slots__ = ()


class CaseId(_Text):
    """Identifies a case within a dataset."""

    __slots__ = ()


class GroupId(_Text):
    """Identifies a group of dependent cases. It must not reveal a person."""

    __slots__ = ()


class EvidenceId(_Text):
    """Identifies a piece of evidence."""

    __slots__ = ()


class ArtifactId(_Text):
    """Identifies an artifact written by a run."""

    __slots__ = ()


@dataclass(frozen=True, slots=True)
class Reference:
    """Reference to a fixed version, written as `name@version`."""

    name: str
    version: int

    def __post_init__(self) -> None:
        if (
            not isinstance(self.name, str)
            or len(self.name) > _MAX_LENGTH
            or not re.fullmatch(_NAME, self.name)
        ):
            raise ValueError(f"invalid reference name: {self.name!r}")
        if type(self.version) is not int or self.version < 1:
            raise ValueError(f"invalid reference version: {self.version!r}")

    @classmethod
    def parse(cls, text: str) -> Self:
        """Read a reference such as `rrf@1`.

        Raises:
            ValueError: If the name or the version is missing or malformed.
        """
        match = re.fullmatch(r"([^@]+)@([1-9][0-9]*)", text)
        if not match:
            raise ValueError(f"invalid reference: {text!r}")
        return cls(match[1], int(match[2]))

    def __str__(self) -> str:
        return f"{self.name}@{self.version}"
