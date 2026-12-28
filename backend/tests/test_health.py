from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200_with_expected_keys() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "BriefReady API"
    assert isinstance(data["gemini_configured"], bool)
    assert isinstance(data["model"], str) and len(data["model"]) > 0
