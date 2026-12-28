from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from google.genai import errors as genai_errors

from app.config import get_model_chain, parse_fallback_models
from app.services.gemini_client import LLMAnalysisDraft, generate_analysis_draft


class _FakeModels:
    def __init__(self, behavior):
        self._behavior = behavior
        self.called_models: list[str] = []

    def generate_content(self, *, model: str, contents: str, config):
        self.called_models.append(model)
        return self._behavior(model)


class _FakeClient:
    def __init__(self, fake_models: _FakeModels):
        self.models = fake_models


def test_parse_fallback_models_and_chain_deduplicate(monkeypatch) -> None:
    parsed = parse_fallback_models(
        " gemini-3.5-flash , gemini-3.5-flash-lite , gemini-3.5-flash-lite , gemini-2.5-flash-lite ",
        "gemini-3.5-flash",
    )
    assert parsed == ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]

    monkeypatch.setattr("app.config.GEMINI_MODEL", "gemini-3.5-flash")
    monkeypatch.setattr(
        "app.config.GEMINI_FALLBACK_MODELS",
        ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"],
    )
    assert get_model_chain() == [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
    ]


def test_fallback_on_429_resource_exhausted(monkeypatch) -> None:
    expected = LLMAnalysisDraft(
        project_title="Fallback Website",
        project_summary="Succeeded on fallback.",
    )

    def behavior(model: str):
        if model == "gemini-3.5-flash":
            raise genai_errors.APIError(
                429,
                {"error": {"code": 429, "message": "RESOURCE_EXHAUSTED"}},
                None,
            )
        return SimpleNamespace(parsed=expected, text=None)

    fake_models = _FakeModels(behavior)
    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(fake_models),
    )

    result = generate_analysis_draft("Build a business website with a contact form.")
    assert result.project_title == "Fallback Website"
    assert fake_models.called_models == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]


def test_fallback_on_404_model_not_found(monkeypatch) -> None:
    expected = LLMAnalysisDraft(
        project_title="404 Fallback Website",
        project_summary="Succeeded on fallback after 404.",
    )

    def behavior(model: str):
        if model == "gemini-3.5-flash":
            raise genai_errors.APIError(
                404,
                {"error": {"code": 404, "message": "NOT_FOUND"}},
                None,
            )
        return SimpleNamespace(parsed=expected, text=None)

    fake_models = _FakeModels(behavior)
    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(fake_models),
    )

    result = generate_analysis_draft("Build a business website with a contact form.")
    assert result.project_title == "404 Fallback Website"
    assert fake_models.called_models == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]


def test_all_models_429_raises_clean_http_429_without_secrets(monkeypatch) -> None:
    def behavior(_model: str):
        raise genai_errors.APIError(
            429,
            {"error": {"code": 429, "message": "RESOURCE_EXHAUSTED"}},
            None,
        )

    fake_models = _FakeModels(behavior)
    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr("app.services.gemini_client.GEMINI_API_KEY", "SUPER_SECRET_KEY_123")
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(fake_models),
    )

    with pytest.raises(HTTPException) as exc_info:
        generate_analysis_draft("Build a business website with a contact form.")

    assert exc_info.value.status_code == 429
    assert "SUPER_SECRET_KEY_123" not in str(exc_info.value.detail)
    assert "temporarily busy across available models" in str(exc_info.value.detail)
    assert fake_models.called_models == [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
    ]
