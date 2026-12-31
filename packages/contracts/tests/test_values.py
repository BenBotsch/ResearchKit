from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal, localcontext

import pytest
from bb_contracts import CalendarDay, Money, Quantity, Timestamp, digest_of


def test_equal_instants_have_one_form() -> None:
    texts = ("2024-01-01T01:30:00.500+01:30", "2024-01-01T00:00:00.5Z")
    stamps = [Timestamp.from_json(text) for text in texts]
    assert stamps[0] == stamps[1]
    assert {stamp.to_json() for stamp in stamps} == {"2024-01-01T00:00:00.500000Z"}
    assert Timestamp.from_json(stamps[0].to_json()) == stamps[0]


def test_rejects_naive_timestamp() -> None:
    with pytest.raises(ValueError, match="time zone"):
        Timestamp(datetime(2024, 1, 1))
    with pytest.raises(ValueError, match="offset"):
        Timestamp.from_json("2024-01-01T00:00:00")


@pytest.mark.parametrize(
    "text",
    [
        "2024-01-01",
        "2024-01-01 00:00:00Z",
        "2024-02-30T00:00:00Z",
        "2016-12-31T23:59:60Z",
        "2024-01-01T00:00:00.1234567Z",
        "2024-01-01T00:00:00+0100",
        "0001-01-01T00:00:00+01:00",
        None,
    ],
)
def test_rejects_malformed_timestamps(text: object) -> None:
    with pytest.raises(ValueError):
        Timestamp.from_json(text)


def test_calendar_day_keeps_its_jurisdiction() -> None:
    day = CalendarDay(date(2024, 1, 1), "DE-BY")
    assert CalendarDay.from_json(day.to_json()) == day
    assert day != CalendarDay(date(2024, 1, 1), "DE")


@pytest.mark.parametrize("jurisdiction", ["", "de", "Germany", "DE-", None])
def test_rejects_missing_jurisdiction(jurisdiction: object) -> None:
    with pytest.raises(ValueError, match="jurisdiction"):
        CalendarDay(date(2024, 1, 1), jurisdiction)  # type: ignore[arg-type]


def test_rejects_calendar_day_with_a_time() -> None:
    with pytest.raises(ValueError, match="without a time"):
        CalendarDay(datetime(2024, 1, 1, tzinfo=UTC), "DE")
    with pytest.raises(ValueError, match="day"):
        CalendarDay.from_json({"day": "20240101", "jurisdiction": "DE"})


def test_equal_quantities_have_equal_digests() -> None:
    assert digest_of(Quantity(5, "kW.h").to_json()) == digest_of(Quantity(5.0, "kW.h").to_json())
    assert digest_of(Quantity(0.0, "Cel").to_json()) == digest_of(Quantity(-0.0, "Cel").to_json())
    assert Quantity(1, "kW") != Quantity(1, "W")


@pytest.mark.parametrize("unit", ["", " ", "k W", "°C", None])
def test_rejects_missing_unit(unit: object) -> None:
    with pytest.raises(ValueError, match="unit"):
        Quantity(1.0, unit)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="unit"):
        Quantity.from_json({"value": 1.0})


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "1", 2**53 + 1, 10**400])
def test_rejects_invalid_quantities(value: object) -> None:
    with pytest.raises(ValueError, match="number"):
        Quantity.from_json({"value": value, "unit": "m"})


def test_equal_amounts_have_one_form() -> None:
    for text in ("1200", "1200.00", "1.2E+3"):
        assert Money(Decimal(text), "EUR").to_json() == {"amount": "1200", "currency": "EUR"}
    assert Money(Decimal("-0.00"), "EUR").to_json()["amount"] == "0"


def test_amounts_are_not_rounded_by_the_decimal_context() -> None:
    with localcontext(prec=3):
        money = Money.from_json({"amount": "-123456.789", "currency": "EUR"})
        assert money.to_json()["amount"] == "-123456.789"


@pytest.mark.parametrize("amount", [1.1, "1", Decimal("NaN"), Decimal("1E+18"), Decimal("1E-19")])
def test_rejects_invalid_amounts(amount: object) -> None:
    with pytest.raises(ValueError, match="amount"):
        Money(amount, "EUR")  # type: ignore[arg-type]


@pytest.mark.parametrize("amount", [1.1, "1_000", " 1", "1e3", "\u0661"])
def test_rejects_malformed_amount_texts(amount: object) -> None:
    with pytest.raises(ValueError, match="amount"):
        Money.from_json({"amount": amount, "currency": "EUR"})


def test_rejects_invalid_currency_and_unknown_fields() -> None:
    with pytest.raises(ValueError, match="currency"):
        Money(Decimal(1), "eur")
    with pytest.raises(ValueError, match="exactly"):
        Money.from_json({"amount": "1", "currency": "EUR", "rounded": True})


def test_offsets_do_not_change_the_instant() -> None:
    zone = timezone(timedelta(hours=-5))
    assert Timestamp(datetime(2023, 12, 31, 19, tzinfo=zone)) == Timestamp(
        datetime(2024, 1, 1, tzinfo=UTC)
    )
