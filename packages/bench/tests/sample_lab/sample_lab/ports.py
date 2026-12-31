"""Interface that the domain of the lab uses."""

from typing import Protocol


class Retriever(Protocol):
    """Search for documents."""

    def search(self, query: str, limit: int) -> list[str]:
        """Return at most `limit` document names, the best first, without repetition."""
        ...
