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


def test_update_returns_501() -> None:
    response = client.post(
        "/update",
        json={
            "current_brief": {
                "id": "brief-1",
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
                "project_title": "Test",
                "project_summary": "Summary",
                "original_request": "Build a portfolio website",
                "requirements": [],
                "ambiguous_phrases": [],
                "missing_decisions": [],
                "deliverables": [],
                "questions": [],
                "ai_consent_granted": True,
            },
            "ai_consent_granted": True,
        },
    )
    assert response.status_code == 501
