import json
from datetime import date

import pytest
from bb_contracts import canonical_json, digest_of


def test_digest_is_order_independent() -> None:
    left = {"b": [1, {"y": None, "x": True}], "a": "ä"}
    right = {"a": "ä", "b": [1, {"x": True, "y": None}]}
    assert digest_of(left) == digest_of(right)
    assert digest_of([1, 2]) != digest_of([2, 1])


def test_canonical_form_is_fixed() -> None:
    """The literals must hold on every platform."""
    value = {"ä": "€\n", "b": [0.1, 1e-7, 1e22, 1, 1.0, -0.0], "a": (True, None)}
    expected = '{"a":[true,null],"b":[0.1,1e-07,1e+22,1,1.0,0.0],"ä":"€\\n"}'
    assert canonical_json(value) == expected.encode("utf-8")
    # Reference value, computed once with sha256sum from the empty object "{}".
    assert str(digest_of({})) == "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


def test_canonical_form_can_be_read_back() -> None:
    raw = canonical_json({"b": [0.1, "ü"], "a": 2**70})
    assert canonical_json(json.loads(raw)) == raw


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
def test_rejects_nan(number: float) -> None:
    with pytest.raises(ValueError, match="NaN"):
        digest_of({"a": [number]})


@pytest.mark.parametrize("value", [{1: "a"}, {None: 1}, {1, 2}, b"a", date(2024, 1, 1), "\ud800"])
def test_rejects_values_without_a_json_form(value: object) -> None:
    with pytest.raises(ValueError):
        digest_of({"a": value})
