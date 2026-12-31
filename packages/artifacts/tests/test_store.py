import json
import multiprocessing
import os
import shutil
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from bb_artifacts import ArtifactStore, CacheKey, NewArtifact
from bb_artifacts.store import MANIFEST_FILE
from bb_contracts import Artifact, ArtifactId, Digest, Reference, RunId, Sensitivity

RUN = RunId("study.baseline.s1.a1")
KEY: dict[str, Any] = {
    "schema": Reference("embedding", 1),
    "data": Digest("1" * 64),
    "access_scope": "reviewer",
    "model": Digest("2" * 64),
    "code": Digest("3" * 64),
    "parameters": {"size": 8, "seed": 1},
}


def source(access_class: str = "public") -> Artifact:
    return Artifact(
        id=ArtifactId("source"),
        uri="source.json",
        media_type="application/json",
        size_bytes=1,
        digest=Digest("0" * 64),
        access_class=Sensitivity(access_class),
        retention="keep-with-study",
    )


def new(name: str = "report.txt", content: bytes | Path = b"text", **fields: Any) -> NewArtifact:
    return NewArtifact(
        ArtifactId(name),
        **{
            "media_type": "text/plain",
            "content": content,
            "retention": "keep-with-study",
            **fields,
        },
    )


def visible(root: Path) -> list[str]:
    """Return all files, also those of an unfinished publication."""
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())


@pytest.fixture
def store(tmp_path: Path) -> ArtifactStore:
    return ArtifactStore(tmp_path / "store")


def test_atomic_publication(store: ArtifactStore, tmp_path: Path) -> None:
    large = tmp_path / "large.bin"
    large.write_bytes(os.urandom(2 * 1024 * 1024 + 1))
    assert store.find(RUN) is None

    published = store.publish(RUN, [new(), new("large.bin", large)], inputs=[source()])

    assert [str(item.id) for item in published] == ["large.bin", "report.txt"]
    assert store.find(RUN) == published
    assert store.path(published[0]).read_bytes() == large.read_bytes()
    assert published[1].uri == f"{RUN}/report.txt"
    assert published[1].size_bytes == 4
    assert visible(store.root) == [f"{RUN}/{n}" for n in (MANIFEST_FILE, "large.bin", "report.txt")]


@pytest.mark.parametrize("error", [KeyboardInterrupt, RuntimeError, MemoryError])
def test_cancelled_run_publishes_nothing(store: ArtifactStore, error: type[BaseException]) -> None:
    def files() -> Iterator[NewArtifact]:
        yield new()
        assert len(visible(store.root)) == 1
        assert store.find(RUN) is None
        raise error

    with pytest.raises(error):
        store.publish(RUN, files(), inputs=[source()])
    assert store.find(RUN) is None
    assert visible(store.root) == []
    assert store.publish(RUN, [new()], inputs=[source()]) == store.find(RUN)


def _killed(root: Path, name: RunId) -> None:
    def files() -> Iterator[NewArtifact]:
        yield new()
        os._exit(7)

    ArtifactStore(root).publish(name, files(), inputs=[source()])


def test_killed_process_publishes_nothing(store: ArtifactStore) -> None:
    process = multiprocessing.get_context("spawn").Process(target=_killed, args=(store.root, RUN))
    process.start()
    process.join(60)
    assert process.exitcode == 7
    assert len(visible(store.root)) == 1  # The rest stays in the staging folder.
    assert store.find(RUN) is None
    assert store.publish(RUN, [new()], inputs=[source()]) == store.find(RUN)


def test_failed_renaming_publishes_nothing(
    store: ArtifactStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    def rename(self: Path, target: Path) -> None:
        raise PermissionError("in use")

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(PermissionError):
        store.publish(RUN, [new()], inputs=[source()])
    assert store.find(RUN) is None
    assert visible(store.root) == []


def test_duplicate_delivery(store: ArtifactStore) -> None:
    first = store.publish(RUN, [new("a"), new("b")], inputs=[source()])
    before = visible(store.root)
    assert store.publish(RUN, [new("b"), new("a")], inputs=[source()]) == first
    assert visible(store.root) == before


@pytest.mark.parametrize(
    "files",
    [
        [new(content=b"other")],
        [new(), new("second")],
        [new(retention="one-year")],
        [new(access_class=Sensitivity.SENSITIVE)],
    ],
)
def test_other_content_is_refused(store: ArtifactStore, files: list[NewArtifact]) -> None:
    first = store.publish(RUN, [new()], inputs=[source()])
    with pytest.raises(ValueError, match="another content is already published"):
        store.publish(RUN, files, inputs=[source()])
    assert store.find(RUN) == first
    assert len(visible(store.root)) == 2


def _deliver(root: Path, content: bytes) -> bool:
    files = [new(f"part-{number}", content) for number in range(20)]
    try:
        ArtifactStore(root).publish(RUN, files, inputs=[source()])
    except ValueError:
        return False
    return True


@pytest.mark.parametrize("contents", [[b"same"] * 12, [b"one", b"two"] * 6])
def test_concurrent_delivery(store: ArtifactStore, contents: list[bytes]) -> None:
    with ProcessPoolExecutor(4, multiprocessing.get_context("spawn")) as pool:
        accepted = list(pool.map(_deliver, [store.root] * len(contents), contents))
    published = store.find(RUN)
    assert published is not None
    winner = store.path(published[0]).read_bytes()
    assert accepted == [content == winner for content in contents]
    assert len(visible(store.root)) == 21


def test_cache_key_scope(store: ArtifactStore) -> None:
    key = CacheKey.of(**KEY)
    others = [
        CacheKey.of(**{**KEY, name: value})
        for name, value in {
            "schema": Reference("embedding", 2),
            "data": Digest("4" * 64),
            "access_scope": "public",
            "model": Digest("4" * 64),
            "code": Digest("4" * 64),
            "parameters": {"size": 8, "seed": 2},
        }.items()
    ]
    assert len({key, *others, CacheKey.of(**{**KEY, "model": None})}) == 8
    assert CacheKey.of(**{**KEY, "parameters": {"seed": 1, "size": 8}}) == key

    published = store.publish(key, [new(content=b"for the reviewer")], inputs=[source()])
    assert store.find(key) == published
    for other in others:
        assert store.find(other) is None
        store.publish(other, [new(content=b"other")], inputs=[source()])
    assert store.path(published[0]).read_bytes() == b"for the reviewer"
    assert store.find(key) == published


def test_cache_entry_is_separate_from_a_run(store: ArtifactStore) -> None:
    key = CacheKey.of(**KEY)
    store.publish(key, [new()], inputs=[source()])
    assert store.find(RunId(key.digest.value)) is None


@pytest.mark.parametrize("change", [{"access_scope": " "}, {"parameters": {"rate": float("nan")}}])
def test_incomplete_cache_key_is_refused(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        CacheKey.of(**{**KEY, **change})


@pytest.mark.parametrize("content", [b"tex", b"Text", b""])
def test_checksum_mismatch(store: ArtifactStore, content: bytes) -> None:
    (artifact,) = store.publish(RUN, [new()], inputs=[source()])
    store.path(artifact).write_bytes(content)
    with pytest.raises(ValueError, match=r"report\.txt was changed after its publication"):
        store.find(RUN)
    with pytest.raises(ValueError, match="was changed"):
        store.publish(RUN, [new()], inputs=[source()])


def test_missing_file_is_an_error(store: ArtifactStore) -> None:
    (artifact,) = store.publish(RUN, [new()], inputs=[source()])
    store.path(artifact).unlink()
    with pytest.raises(FileNotFoundError):
        store.find(RUN)


def test_changed_manifest_is_refused(store: ArtifactStore) -> None:
    store.publish(RUN, [new()], inputs=[source("restricted")])
    path = store.root / RUN.value / MANIFEST_FILE
    content = path.read_bytes()
    for old, changed, message in (
        (b"restricted", b"public", "was changed"),
        (b'"1.0"', b'"2.0"', "unknown schema_version"),
        (b'"digest":"', b'"extra":1,"digest":"', "unknown form|was changed"),
    ):
        assert old in content
        path.write_bytes(content.replace(old, changed))
        with pytest.raises(ValueError, match=message):
            store.find(RUN)
    path.write_text(json.dumps([]))
    with pytest.raises(ValueError, match="unknown form"):
        store.find(RUN)


def test_entry_of_another_role_is_refused(store: ArtifactStore) -> None:
    key, other = CacheKey.of(**KEY), CacheKey.of(**{**KEY, "access_scope": "public"})
    store.publish(key, [new()], inputs=[source()])
    folder = store.root / "_cache"
    shutil.copytree(folder / key.digest.value, folder / other.digest.value)
    with pytest.raises(ValueError, match="does not belong to"):
        store.find(other)


def test_access_class_is_inherited(store: ArtifactStore) -> None:
    inputs = [source(), source("restricted")]
    files = [new("a"), new("b", access_class=Sensitivity.SENSITIVE)]
    published = store.publish(RUN, files, inputs=inputs)
    assert [item.access_class.value for item in published] == ["restricted", "sensitive"]
    assert [item.retention for item in published] == ["keep-with-study"] * 2


@pytest.mark.parametrize(
    ("files", "inputs", "message"),
    [
        ([new(access_class=Sensitivity.PUBLIC)], [source("restricted")], "its inputs are"),
        ([new()], [], "no input is given"),
        ([], [source()], "at least one file"),
        ([new(), new()], [source()], "appears twice"),
        ([new("nul.txt")], [source()], "reserved name"),
        ([new(media_type="text")], [source()], "media_type"),
        ([new(retention="")], [source()], "retention"),
    ],
)
def test_invalid_publication_is_refused(
    store: ArtifactStore, files: list[NewArtifact], inputs: list[Artifact], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        store.publish(RUN, files, inputs=inputs)
    assert store.find(RUN) is None
    assert not store.root.exists() or visible(store.root) == []


def test_reserved_run_name_is_refused(store: ArtifactStore) -> None:
    with pytest.raises(ValueError, match="reserved name"):
        store.publish(RunId("con"), [new()], inputs=[source()])
