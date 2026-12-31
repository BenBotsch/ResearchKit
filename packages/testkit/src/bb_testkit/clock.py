"""Clock that moves only when a test asks for it."""

from datetime import UTC, datetime, timedelta

from bb_contracts import Timestamp


class FakeClock:
    """Replacement for the argument `clock` of `execute` and `score`.

    Without a step the time stands still. With a step it moves on after every reading.
    """

    def __init__(
        self,
        start: datetime = datetime(2026, 1, 1, tzinfo=UTC),
        *,
        step: timedelta = timedelta(0),
    ) -> None:
        self._moment = Timestamp(start).moment
        self._step = _forward(step)

    def __call__(self) -> Timestamp:
        """Return the current time."""
        moment = self._moment
        self._moment += self._step
        return Timestamp(moment)

    def advance(self, duration: timedelta) -> None:
        """Move the time forward.

        Raises:
            ValueError: If the duration is negative.
        """
        self._moment += _forward(duration)


def _forward(duration: timedelta) -> timedelta:
    if duration < timedelta(0):
        raise ValueError("a clock does not run backwards")
    return duration
