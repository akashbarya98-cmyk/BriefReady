from fastapi.testclient import TestClient

from app.config import parse_allowed_origins
from app.main import app

client = TestClient(app)


def test_root_returns_200_service_info() -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "BriefReady API"
    assert data["status"] == "ok"
    assert data["health"] == "/health"
    assert data["docs"] == "/docs"


def test_health_returns_200_with_expected_keys() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "BriefReady API"
    assert isinstance(data["gemini_configured"], bool)
    assert isinstance(data["model"], str) and len(data["model"]) > 0


def test_parse_allowed_origins_strips_whitespace_and_trailing_slashes() -> None:
    parsed = parse_allowed_origins(
        " https://briefready.pages.dev/ , http://localhost:5173/// , "
    )
    assert parsed == ["https://briefready.pages.dev", "http://localhost:5173"]
