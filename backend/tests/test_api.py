from fastapi.testclient import TestClient

from app.api.routes import analysis as analysis_route
from app.main import app
from app.models.report import Finding, RepositoryInfo, RepositorySnapshot, Severity

client = TestClient(app)


def fake_snapshot() -> RepositorySnapshot:
    return RepositorySnapshot(
        metadata=RepositoryInfo(
            url="https://github.com/owner/repository",
            owner="owner",
            name="repository",
            description="A test repository",
            default_branch="main",
            stars=12,
            forks=3,
            open_issues=1,
            language="Python",
            size_kb=42,
            topics=["testing"],
        ),
        total_files_found=2,
        files_analyzed=1,
        files_skipped=1,
        total_source_size=25,
        findings=[
            Finding(
                title="TODO comment in source",
                severity=Severity.LOW,
                category="Code Quality",
                file="README.md",
                line=1,
                description="The file contains an explicit unfinished-work marker.",
                evidence=["TODO: follow up"],
                recommendation="Resolve the item.",
            )
        ],
    )


class StubAnalyzer:
    async def analyze(self, repository_url: str) -> RepositorySnapshot:
        return fake_snapshot()


def test_health_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_valid_github_url(monkeypatch) -> None:
    monkeypatch.setattr(analysis_route, "analyzer", StubAnalyzer())
    response = client.post(
        "/api/analyze",
        json={"repository_url": "https://github.com/torvalds/linux"},
    )

    assert response.status_code == 200
    assert response.json()["repository"]["name"] == "repository"
    assert response.json()["statistics"]["files_analyzed"] == 1
    assert response.json()["phase"] == "Phase 5 — AI analysis and deterministic scoring"
    assert response.json()["overall_score"] is not None
    assert response.json()["scoring_version"] == "2.0"
    assert response.json()["score_low"] <= response.json()["overall_score"]
    assert response.json()["score_high"] >= response.json()["overall_score"]
    assert response.json()["coverage_ratio"] == 0.5
    assert response.json()["analyzed_loc"] == 0
    assert isinstance(response.json()["score_breakdown"], dict)
    assert isinstance(response.json()["category_scores"], list)
    assert len(response.json()["category_scores"]) == 5
    assert response.json()["ai_enabled"] is False
    assert response.json()["findings"][0]["category"] == "Code Quality"
    assert response.json()["findings"][0]["file"] == "README.md"
    assert response.json()["dependencies"]["has_dependency_management"] is False
    assert response.json()["testing"]["tests_detected"] is False


def test_invalid_github_url() -> None:
    response = client.post(
        "/api/analyze",
        json={"repository_url": "https://gitlab.com/owner/repository"},
    )

    assert response.status_code == 400


def test_github_url_with_trailing_slash(monkeypatch) -> None:
    monkeypatch.setattr(analysis_route, "analyzer", StubAnalyzer())
    response = client.post(
        "/api/analyze",
        json={"repository_url": "https://github.com/owner/repository/"},
    )

    assert response.status_code == 200
    assert response.json()["repository"]["url"] == "https://github.com/owner/repository"


def test_github_url_with_git_suffix(monkeypatch) -> None:
    monkeypatch.setattr(analysis_route, "analyzer", StubAnalyzer())
    response = client.post(
        "/api/analyze",
        json={"repository_url": "https://github.com/owner/repository.git"},
    )

    assert response.status_code == 200
    assert response.json()["repository"]["name"] == "repository"


def test_invalid_repository_input() -> None:
    response = client.post("/api/analyze", json={"repository_url": "not-a-url"})

    assert response.status_code == 400
    assert "GitHub" in response.json()["error"]

def test_ai_analysis_is_exposed_in_api(monkeypatch) -> None:
    monkeypatch.setattr(
        analysis_route,
        "analyzer",
        StubAnalyzer(),
    )

    async def fake_ai_analysis(
        snapshot,
        *,
        overall_score=None,
        category_scores=None,
    ):
        from app.ai.analyzer import AIAnalysisResult

        return AIAnalysisResult(
            summary="AI generated project summary.",
            strengths=["Clear project structure"],
            weaknesses=["Testing can be improved"],
            architecture_insight="The project uses a layered architecture.",
            documentation_insight="Documentation can be expanded.",
            recommendations=["Add more integration tests"],
        )

    monkeypatch.setattr(
        analysis_route,
        "analyze_with_ai",
        fake_ai_analysis,
    )

    response = client.post(
        "/api/analyze",
        json={
            "repository_url": "https://github.com/owner/repository"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["ai_enabled"] is True
    assert data["summary"] == "AI generated project summary."
    assert data["strengths"] == ["Clear project structure"]
    assert data["weaknesses"] == ["Testing can be improved"]
    assert (
        data["architecture_insight"]
        == "The project uses a layered architecture."
    )
    assert (
        data["documentation_insight"]
        == "Documentation can be expanded."
    )
    assert data["recommendations"] == [
        "Add more integration tests"
    ] 
