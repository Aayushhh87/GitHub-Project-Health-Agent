import asyncio
import base64
import time

from app.analyzer.repository import RepositoryAnalyzer
from app.github.client import GitHubApiError
from app.github.repository import GitHubRepository


def _entry(path: str, size: int = 1) -> dict[str, object]:
    return {"path": path, "type": "blob", "size": size}


def test_concurrent_fetch_preserves_file_order_and_limits_in_flight(
    monkeypatch,
) -> None:
    from app.analyzer import repository as repository_module

    monkeypatch.setattr(repository_module, "MAX_FILES", 4)
    monkeypatch.setenv("FETCH_CONCURRENCY", "2")
    analyzer = RepositoryAnalyzer()
    active = 0
    maximum = 0

    async def fake_metadata(self):
        return {"name": "repository", "default_branch": "main"}

    async def fake_tree(self, reference):
        return {"tree": [_entry(f"src/{index}.py") for index in range(4)]}

    async def fake_contents(self, path, reference):
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        await asyncio.sleep((4 - int(path[4])) * 0.005)
        active -= 1
        return {
            "type": "file",
            "content": base64.b64encode(path.encode()).decode(),
        }

    monkeypatch.setattr(GitHubRepository, "metadata", fake_metadata)
    monkeypatch.setattr(GitHubRepository, "tree", fake_tree)
    monkeypatch.setattr(GitHubRepository, "file_contents", fake_contents)

    snapshot = asyncio.run(
        analyzer.analyze("https://github.com/owner/repository")
    )

    assert [file.path for file in snapshot.files] == [
        "src/0.py",
        "src/1.py",
        "src/2.py",
        "src/3.py",
    ]
    assert [file.content for file in snapshot.files] == [
        "src/0.py",
        "src/1.py",
        "src/2.py",
        "src/3.py",
    ]
    assert maximum == 2


def test_rate_limit_stops_new_requests_and_returns_partial_snapshot(
    monkeypatch,
) -> None:
    from app.analyzer import repository as repository_module

    monkeypatch.setattr(repository_module, "MAX_FILES", 5)
    monkeypatch.setenv("FETCH_CONCURRENCY", "1")
    analyzer = RepositoryAnalyzer()
    requested: list[str] = []

    async def fake_metadata(self):
        return {"name": "repository", "default_branch": "main"}

    async def fake_tree(self, reference):
        return {"tree": [_entry(f"{index}.py") for index in range(5)]}

    async def fake_contents(self, path, reference):
        requested.append(path)
        raise GitHubApiError("limited", kind="rate_limit")

    monkeypatch.setattr(GitHubRepository, "metadata", fake_metadata)
    monkeypatch.setattr(GitHubRepository, "tree", fake_tree)
    monkeypatch.setattr(GitHubRepository, "file_contents", fake_contents)

    snapshot = asyncio.run(
        analyzer.analyze("https://github.com/owner/repository")
    )

    assert requested == ["0.py"]
    assert snapshot.truncated is True
    assert snapshot.truncation_reason == (
        "GitHub API rate limit reached while fetching files."
    )
    assert snapshot.files_analyzed == 0
    assert snapshot.files_skipped == 5


def test_mocked_latency_benchmark_is_faster_than_sequential(
    monkeypatch,
) -> None:
    from app.analyzer import repository as repository_module

    monkeypatch.setattr(repository_module, "MAX_FILES", 100)
    monkeypatch.setenv("FETCH_CONCURRENCY", "8")
    analyzer = RepositoryAnalyzer()

    async def fake_metadata(self):
        return {"name": "repository", "default_branch": "main"}

    async def fake_tree(self, reference):
        return {"tree": [_entry(f"{index}.py") for index in range(100)]}

    async def fake_contents(self, path, reference):
        await asyncio.sleep(0.05)
        return {
            "type": "file",
            "content": base64.b64encode(b"x").decode(),
        }

    monkeypatch.setattr(GitHubRepository, "metadata", fake_metadata)
    monkeypatch.setattr(GitHubRepository, "tree", fake_tree)
    monkeypatch.setattr(GitHubRepository, "file_contents", fake_contents)

    started = time.perf_counter()
    snapshot = asyncio.run(
        analyzer.analyze("https://github.com/owner/repository")
    )
    elapsed = time.perf_counter() - started

    assert snapshot.files_analyzed == 100
    assert elapsed < 5
