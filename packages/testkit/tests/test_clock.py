"""The clock moves only on request."""

from datetime import UTC, datetime, timedelta

import pytest
from bb_contracts import Timestamp
from bb_testkit import FakeClock

START = datetime(2026, 3, 1, 12, tzinfo=UTC)


def test_time_stands_still_until_it_is_moved() -> None:
    clock = FakeClock(START)
    assert clock() == clock() == Timestamp(START)
    clock.advance(timedelta(hours=1))
    assert clock() == Timestamp(START + timedelta(hours=1))


def test_step_follows_every_reading() -> None:
    clock = FakeClock(START, step=timedelta(seconds=2))
    assert [clock().moment.second for _ in range(3)] == [0, 2, 4]


def test_clock_refuses_the_past_and_local_time() -> None:
    with pytest.raises(ValueError, match="backwards"):
        FakeClock(START, step=timedelta(seconds=-1))
    with pytest.raises(ValueError, match="backwards"):
        FakeClock(START).advance(timedelta(seconds=-1))
    with pytest.raises(ValueError):
        FakeClock(START.replace(tzinfo=None))
