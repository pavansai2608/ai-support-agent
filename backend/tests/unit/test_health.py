import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.api.main import create_app
from backend.settings import Settings


def make_settings(**overrides) -> Settings:
    values = {
        "postgres_host": "db.invalid",
        "postgres_port": 5432,
        "postgres_user": "user",
        "postgres_password": "p@ss/word",
        "postgres_db": "app",
        "qdrant_url": "http://qdrant.invalid:6333",
        "cors_origins": "http://localhost:3000",
        "dependency_timeout_seconds": 0.2,
    }
    return Settings(_env_file=None, **(values | overrides))


async def passing() -> None:
    return None


async def failing() -> None:
    raise ConnectionError("password=hunter2")


def get_health(checks):
    app = create_app(make_settings())
    with TestClient(app) as client:
        app.state.checks = checks
        return client.get("/health")


def test_all_dependencies_up():
    response = get_health({"postgres": passing, "qdrant": passing})
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "dependencies": {"postgres": "ok", "qdrant": "ok"},
    }


def test_one_dependency_down_returns_503_without_leaking_details(caplog):
    response = get_health({"postgres": failing, "qdrant": passing})
    assert response.status_code == 503
    assert response.json()["dependencies"] == {"postgres": "down", "qdrant": "ok"}
    assert "hunter2" not in response.text
    assert "hunter2" not in caplog.text


def test_cors_allows_only_listed_origins():
    with TestClient(create_app(make_settings())) as client:
        headers = {"Access-Control-Request-Method": "GET"}
        allowed = client.options("/health", headers=headers | {"Origin": "http://localhost:3000"})
        blocked = client.options("/health", headers=headers | {"Origin": "http://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in blocked.headers


def test_cors_wildcard_is_rejected():
    with pytest.raises(ValidationError):
        make_settings(cors_origins="*")


def test_password_is_escaped_and_hidden():
    settings = make_settings()
    assert settings.database_url.password == "p@ss/word"
    assert "p@ss" not in str(settings.database_url)
    assert "p@ss" not in repr(settings)
