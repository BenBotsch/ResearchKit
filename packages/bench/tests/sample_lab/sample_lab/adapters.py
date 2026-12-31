"""Adapter that reads real files."""

from pathlib import Path


class FileRetriever:
    """Rank text files by the number of query words that they contain."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def search(self, query: str, limit: int) -> list[str]:
        words = set(query.lower().split())
        hits = {
            path.stem: len(words & set(path.read_text(encoding="utf-8").lower().split()))
            for path in self._folder.glob("*.txt")
        }
        ranked = sorted((name for name in hits if hits[name]), key=lambda name: (-hits[name], name))
        return ranked[:limit]


NOT_CALLABLE = "text"
