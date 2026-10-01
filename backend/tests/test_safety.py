import importlib

from fastapi.testclient import TestClient

from app.main import app


def test_default_cors_allows_localhost() -> None:
    response = TestClient(app).options(
        "/api/healthz",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_configured_cors_origin_is_accepted(monkeypatch) -> None:
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://demo.example")
    main_module = importlib.import_module("app.main")
    reloaded = importlib.reload(main_module)

    response = TestClient(reloaded.app).options(
        "/api/healthz",
        headers={
            "Origin": "https://demo.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://demo.example"


def test_unknown_cors_origin_is_rejected() -> None:
    response = TestClient(app).options(
        "/api/healthz",
        headers={
            "Origin": "https://unknown.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert "access-control-allow-origin" not in response.headers


def test_analysis_rate_limit_returns_retry_after(monkeypatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "30")
    app.state.analysis_rate_limiter.reset()
    client = TestClient(app)

    first = client.post("/api/analyze", json={"repository_url": "invalid"})
    second = client.post("/api/analyze", json={"repository_url": "invalid"})
    limited = client.post("/api/analyze", json={"repository_url": "invalid"})

    assert first.status_code == 400
    assert second.status_code == 400
    assert limited.status_code == 429
    assert limited.json()["error"].startswith("Analysis rate limit exceeded")
    assert int(limited.headers["retry-after"]) >= 1

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    app.state.analysis_rate_limiter.reset()


def test_analysis_rate_limit_is_per_client_ip(monkeypatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "30")
    monkeypatch.setenv("TRUST_PROXY", "true")
    app.state.analysis_rate_limiter.reset()
    client = TestClient(app)

    first = client.post(
        "/api/analyze",
        headers={"X-Forwarded-For": "198.51.100.1"},
        json={"repository_url": "invalid"},
    )
    same_ip = client.post(
        "/api/analyze",
        headers={"X-Forwarded-For": "198.51.100.1"},
        json={"repository_url": "invalid"},
    )
    other_ip = client.post(
        "/api/analyze",
        headers={"X-Forwarded-For": "198.51.100.2"},
        json={"repository_url": "invalid"},
    )

    assert first.status_code == 400
    assert same_ip.status_code == 429
    assert other_ip.status_code == 400

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    monkeypatch.setenv("TRUST_PROXY", "false")
    app.state.analysis_rate_limiter.reset()


def test_health_endpoint_is_never_rate_limited(monkeypatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "1")
    app.state.analysis_rate_limiter.reset()
    client = TestClient(app)

    for _ in range(3):
        response = client.get("/api/healthz")
        assert response.status_code == 200

    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    app.state.analysis_rate_limiter.reset()
