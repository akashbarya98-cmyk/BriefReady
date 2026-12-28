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


def test_analyze_returns_501() -> None:
    response = client.post(
        "/analyze",
        json={"original_request": "Build a portfolio website", "ai_consent_granted": True},
    )
    assert response.status_code == 501
