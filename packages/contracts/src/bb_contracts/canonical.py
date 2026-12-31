"""Canonical JSON and the digest derived from it."""

import json
import math
from hashlib import sha256
from typing import Any

from bb_contracts.identity import Digest


def canonical_json(value: object) -> bytes:
    """Serialise a JSON value so that equal content yields equal bytes.

    Object keys are sorted by code point, no whitespace is added and the text is UTF-8.
    Integers and floats stay distinct, so `1` and `1.0` differ. Negative zero becomes
    `0.0`. Strings are not normalised, because that would change the content.

    Args:
        value: Combination of dict, list, tuple, str, int, float, bool and None.

    Returns:
        The canonical bytes.

    Raises:
        ValueError: If the value contains NaN, infinity, a key that is not a string,
            invalid Unicode or a type that JSON does not know.
    """
    text = json.dumps(
        _checked(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return text.encode("utf-8")


def digest_of(value: object) -> Digest:
    """Return the SHA-256 digest of the canonical JSON of a value."""
    return Digest(sha256(canonical_json(value)).hexdigest())


def _checked(value: object) -> object:
    """Copy a value and reject what `json.dumps` would convert silently."""
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("NaN and infinity have no canonical form")
        return value + 0.0  # Turns -0.0 into 0.0, because both compare as equal.
    if value is None or isinstance(value, str | int):
        return value
    if isinstance(value, list | tuple):
        return [_checked(item) for item in value]
    if isinstance(value, dict):
        for key in value:
            if not isinstance(key, str):
                raise ValueError(f"object key {key!r} is not a string")
        return {key: _checked(item) for key, item in value.items()}
    raise ValueError(f"{type(value).__name__} is not a JSON type")


def parse_json(text: str | bytes) -> Any:
    """Read strict JSON.

    Raises:
        ValueError: If the text is no JSON, contains a name twice in one object or a constant
            such as NaN, or is nested too deeply.
    """
    try:
        return json.loads(text, object_pairs_hook=_distinct, parse_constant=_no_constant)
    except RecursionError as error:
        raise ValueError("the JSON is nested too deeply") from error


def _distinct(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("an object contains a name twice")
    return data


def _no_constant(name: str) -> object:
    raise ValueError(f"{name} is not a JSON number")
