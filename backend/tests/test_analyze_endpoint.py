from fastapi.testclient import TestClient

from app.main import app
from app.schemas import PriorityLevel, ProvenanceStatus, RequirementCategory
from app.services.gemini_client import (
    LLMAmbiguousPhraseDraft,
    LLMAnalysisDraft,
    LLMDeliverableDraft,
    LLMMissingDecisionDraft,
    LLMQuestionDraft,
    LLMRequirementDraft,
)

client = TestClient(app)


def test_analyze_rejects_missing_consent_with_400() -> None:
    response = client.post(
        "/analyze",
        json={
            "original_request": "Build a modern business website with a contact form as soon as possible.",
            "ai_consent_granted": False,
        },
    )
    assert response.status_code == 400


def test_analyze_rejects_too_short_request_with_422() -> None:
    response = client.post(
        "/analyze",
        json={
            "original_request": "hi",
            "ai_consent_granted": True,
        },
    )
    assert response.status_code == 422


def test_analyze_success_preserves_original_and_enforces_authority(monkeypatch) -> None:
    raw_request = "  Build a modern business website with a contact form as soon as possible.  "

    mock_draft = LLMAnalysisDraft(
        project_title="Business Website",
        project_summary="Client wants a modern business website with a contact form ASAP.",
        requirements=[
            LLMRequirementDraft(
                title="Contact Form",
                description="Include a working contact form.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="contact form",
            ),
            LLMRequirementDraft(
                title="Hallucinated Blog",
                description="Add a full blog engine.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="full blog engine",
            ),
        ],
        ambiguous_phrases=[
            LLMAmbiguousPhraseDraft(
                phrase="modern",
                reason="Subjective style.",
                clarification_needed="Provide reference websites.",
            ),
            LLMAmbiguousPhraseDraft(
                phrase="as soon as possible",
                reason="No concrete deadline.",
                clarification_needed="Provide target launch date.",
            ),
        ],
        missing_decisions=[
            LLMMissingDecisionDraft(
                topic="Budget",
                details="No budget range provided.",
                impact=PriorityLevel.high,
            )
        ],
        deliverables=[
            LLMDeliverableDraft(
                title="Business Website",
                description="Responsive business website.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="business website",
            )
        ],
        questions=[
            LLMQuestionDraft(
                question="What is your target launch date?",
                why_it_matters="Clarifies 'as soon as possible'.",
                priority=PriorityLevel.high,
                related_topic="Timeline",
            ),
            LLMQuestionDraft(
                question="Which fields should the contact form collect?",
                why_it_matters="Defines form scope.",
                priority=PriorityLevel.medium,
                related_topic="Features",
            ),
        ],
    )

    monkeypatch.setattr(
        "app.services.analyze_pipeline.generate_analysis_draft",
        lambda _req: mock_draft,
    )

    response = client.post(
        "/analyze",
        json={
            "original_request": raw_request,
            "ai_consent_granted": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    brief = body["brief"]

    assert brief["original_request"] == raw_request
    assert len(brief["requirements"]) == 2
    assert brief["requirements"][0]["provenance"] == "client_stated"
    assert brief["requirements"][1]["provenance"] == "ai_suggestion"
    assert brief["requirements"][1]["evidence_quote"] is None
    assert brief["requirements"][1]["downgrade_reason"] is not None

    assert len(brief["ambiguous_phrases"]) == 2
    assert brief["missing_decisions"][0]["provenance"] == "to_be_confirmed"
    assert brief["deliverables"][0]["provenance"] == "client_stated"
    assert [q["priority_rank"] for q in brief["questions"]] == [1, 2]
