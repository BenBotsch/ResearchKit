"""Time values, physical quantities and amounts of money.

Every type has one JSON form per value, so equal values lead to equal digests.
"""

import math
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Self

_RFC3339 = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_JURISDICTION = re.compile(r"[A-Z]{2}(?:-[A-Z0-9]{1,3})?")
_UNIT = re.compile(r"[!-~]{1,32}")
_CURRENCY = re.compile(r"[A-Z]{3}")
_AMOUNT = re.compile(r"-?[0-9]{1,18}(?:\.[0-9]{1,18})?")
_MAX_DIGITS = 18


@dataclass(frozen=True, slots=True)
class Timestamp:
    """Point in time, stored in UTC with microsecond precision."""

    moment: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.moment, datetime) or self.moment.utcoffset() is None:
            raise ValueError("a timestamp needs a time zone")
        try:
            moment = self.moment.astimezone(UTC)
        except OverflowError as error:
            raise ValueError("the timestamp is out of range in UTC") from error
        object.__setattr__(self, "moment", moment)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an RFC 3339 timestamp with an offset.

        Leap seconds and more than six fractional digits are rejected, because they
        cannot be stored without a loss.

        Raises:
            ValueError: If the text is malformed or has no offset.
        """
        if not isinstance(data, str) or not _RFC3339.fullmatch(data):
            raise ValueError(f"not an RFC 3339 timestamp with an offset: {data!r}")
        return cls(datetime.fromisoformat(data))

    def to_json(self) -> str:
        """Return the RFC 3339 text in UTC with the suffix `Z`."""
        return self.moment.replace(tzinfo=None).isoformat() + "Z"


@dataclass(frozen=True, slots=True)
class CalendarDay:
    """Calendar day in a jurisdiction, for legal data without a time of day.

    The jurisdiction has the form of an ISO 3166 code such as `DE` or `DE-BY`. `EU` is
    possible as well. Only the form is checked.
    """

    day: date
    jurisdiction: str

    def __post_init__(self) -> None:
        if not isinstance(self.day, date) or isinstance(self.day, datetime):
            raise ValueError("a calendar day needs a date without a time")
        _require(_JURISDICTION, self.jurisdiction, "jurisdiction")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `day` and `jurisdiction`.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        day, jurisdiction = _fields(data, "day", "jurisdiction")
        return cls(date.fromisoformat(_require(_DAY, day, "day")), _text(jurisdiction))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {"day": self.day.isoformat(), "jurisdiction": self.jurisdiction}


@dataclass(frozen=True, slots=True)
class Quantity:
    """Physical value with a unit.

    The unit is printable ASCII without spaces. UCUM codes such as `kW.h` and `Cel` are
    recommended, and `1` marks a value without a dimension. Units are neither checked
    against a list nor converted.
    """

    value: float
    unit: str

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, int | float):
            raise ValueError(f"not a number: {self.value!r}")
        try:
            value = float(self.value)
        except OverflowError as error:
            raise ValueError("the number is too large") from error
        if not math.isfinite(value) or value != self.value:
            raise ValueError(f"not an exact finite number: {self.value!r}")
        _require(_UNIT, self.unit, "unit")
        object.__setattr__(self, "value", value + 0.0)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `value` and `unit`.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        value, unit = _fields(data, "value", "unit")
        if not isinstance(value, int | float):
            raise ValueError(f"not a number: {value!r}")
        return cls(value, _text(unit))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {"value": self.value, "unit": self.unit}


@dataclass(frozen=True, slots=True)
class Money:
    """Exact decimal amount in the main unit of a currency.

    The currency has the form of an ISO 4217 code. Floats are rejected, because they
    cannot represent most decimal amounts.
    """

    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise ValueError("an amount needs a finite Decimal")
        exponent = self.amount.as_tuple().exponent
        if (
            not isinstance(exponent, int)
            or abs(exponent) > _MAX_DIGITS
            or self.amount.adjusted() >= _MAX_DIGITS
        ):
            raise ValueError("an amount has at most 18 digits on each side of the point")
        _require(_CURRENCY, self.currency, "currency")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `amount` as text and `currency`.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        amount, currency = _fields(data, "amount", "currency")
        return cls(Decimal(_require(_AMOUNT, amount, "amount")), _text(currency))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form without trailing zeros in the amount."""
        # Decimal.normalize would round to the precision of the current context.
        text = format(abs(self.amount) if self.amount == 0 else self.amount, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return {"amount": text, "currency": self.currency}


def _require(pattern: re.Pattern[str], value: object, name: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(f"missing or invalid {name}: {value!r}")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError(f"not a text: {value!r}")
    return value


def _fields(data: object, *names: str) -> tuple[object, ...]:
    if not isinstance(data, dict) or data.keys() != set(names):
        raise ValueError(f"expected an object with exactly the fields {', '.join(names)}")
    return tuple(data[name] for name in names)
