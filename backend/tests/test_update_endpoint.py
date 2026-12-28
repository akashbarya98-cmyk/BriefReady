from fastapi.testclient import TestClient

from app.main import app
from app.schemas import (
    AmbiguousPhrase,
    BriefDocument,
    ClarificationQuestion,
    ClientAnswer,
    DeliverableItem,
    EvidenceMatchType,
    MissingDecision,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
    RequirementItem,
)
from app.services.gemini_client import (
    LLMUpdateAmbiguousDraft,
    LLMUpdateDecisionDraft,
    LLMUpdateDeliverableDraft,
    LLMUpdateDraft,
    LLMUpdateQuestionDraft,
    LLMUpdateRequirementDraft,
)

client = TestClient(app)


def _sample_brief(answers: list[ClientAnswer] | None = None) -> BriefDocument:
    return BriefDocument(
        id="brief-123",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        project_title="Business Website",
        project_summary="Client wants a modern business website with a contact form.",
        original_request="  Build a modern business website with a contact form as soon as possible.  ",
        requirements=[
            RequirementItem(
                id="req-1",
                title="Contact Form",
                description="Include a working contact form.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="contact form",
                evidence_match_type=EvidenceMatchType.verbatim,
            ),
            RequirementItem(
                id="req-manual",
                title="Custom Accessibility Standard",
                description="WCAG 2.1 AA compliance manually added by freelancer.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote=None,
                evidence_match_type=EvidenceMatchType.none,
                is_manually_edited=True,
            ),
        ],
        ambiguous_phrases=[
            AmbiguousPhrase(
                id="amb-1",
                phrase="modern",
                reason="Subjective aesthetic term.",
                clarification_needed="Share reference websites.",
                resolved=False,
            ),
            AmbiguousPhrase(
                id="amb-2",
                phrase="as soon as possible",
                reason="No concrete deadline.",
                clarification_needed="Provide target launch date.",
                resolved=False,
            ),
        ],
        missing_decisions=[
            MissingDecision(
                id="dec-1",
                topic="Page Count & Budget",
                details="Number of pages and budget not specified.",
                impact=PriorityLevel.high,
                provenance="to_be_confirmed",
            ),
            MissingDecision(
                id="dec-2",
                topic="Hosting Provider",
                details="Hosting provider not specified.",
                impact=PriorityLevel.medium,
                provenance="to_be_confirmed",
            ),
        ],
        deliverables=[
            DeliverableItem(
                id="del-fp",
                title="Discovery Wireframes",
                description="Low-fidelity wireframes proposed by freelancer.",
                provenance=ProvenanceStatus.freelancer_proposed,
                evidence_quote=None,
                included=True,
                is_manually_edited=False,
            )
        ],
        questions=[
            ClarificationQuestion(
                id="q-1",
                question="How many pages do you need and what is your budget?",
                why_it_matters="Defines scope and pricing.",
                priority=PriorityLevel.high,
                priority_rank=1,
                related_topic="Scope & Budget",
                answered=False,
            ),
            ClarificationQuestion(
                id="q-2",
                question="Which hosting provider do you prefer?",
                why_it_matters="Determines deployment setup.",
                priority=PriorityLevel.medium,
                priority_rank=2,
                related_topic="Hosting",
                answered=False,
            ),
        ],
        client_answers=answers or [],
        freelancer_notes="Client prefers clean typography.",
        ai_consent_granted=True,
    )


def test_update_rejects_missing_consent_with_400() -> None:
    brief = _sample_brief(
        answers=[
            ClientAnswer(
                id="ans-1",
                question_id="q-1",
                question_text="Pages and budget?",
                answer_text="5 pages and $1,500",
                attested_by_freelancer=True,
                source_channel="Email",
                attested_at="2026-01-02T10:00:00Z",
            )
        ]
    )
    response = client.post(
        "/update",
        json={"current_brief": brief.model_dump(), "ai_consent_granted": False},
    )
    assert response.status_code == 400


def test_update_rejects_zero_or_unattested_answers_with_400() -> None:
    # Zero answers
    res_empty = client.post(
        "/update",
        json={"current_brief": _sample_brief([]).model_dump(), "ai_consent_granted": True},
    )
    assert res_empty.status_code == 400

    # Only unattested answer
    unattested = [
        ClientAnswer(
            id="ans-unattested",
            question_id="q-1",
            question_text="Pages and budget?",
            answer_text="5 pages and $1,500",
            attested_by_freelancer=False,
            source_channel="Email",
            attested_at="2026-01-02T10:00:00Z",
        )
    ]
    res_unattested = client.post(
        "/update",
        json={
            "current_brief": _sample_brief(unattested).model_dump(),
            "ai_consent_granted": True,
        },
    )
    assert res_unattested.status_code == 400


def test_update_enforces_attestation_preservation_and_downgrades(monkeypatch) -> None:
    answers = [
        ClientAnswer(
            id="ans-1",
            question_id="q-1",
            question_text="How many pages do you need and what is your budget?",
            answer_text="We need 5 pages: Home, About, Services, Portfolio, and Contact. Budget is $1,500 and launch in 3 weeks.",
            attested_by_freelancer=True,
            source_channel="Email",
            attested_at="2026-01-02T10:30:00Z",
        ),
        ClientAnswer(
            id="ans-unattested",
            question_id=None,
            question_text="Extra note",
            answer_text="Maybe add a podcast.",
            attested_by_freelancer=False,
            source_channel="Call",
            attested_at="2026-01-02T11:00:00Z",
        ),
    ]
    brief = _sample_brief(answers=answers)

    mock_draft = LLMUpdateDraft(
        project_title="Business Website (5 Pages)",
        project_summary="5-page business website with contact form, $1,500 budget, 3-week launch.",
        requirements=[
            LLMUpdateRequirementDraft(
                id="req-1",
                title="Contact Form",
                description="Include a working contact form.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="contact form",
            ),
            LLMUpdateRequirementDraft(
                id="req-2",
                title="5 Website Pages",
                description="Home, About, Services, Portfolio, and Contact pages.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="5 pages: Home, About, Services, Portfolio, and Contact",
                source_answer_id="ans-1",
            ),
            LLMUpdateRequirementDraft(
                id="req-hallucinated",
                title="E-commerce Checkout",
                description="Full shopping cart.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="Stripe checkout",
                source_answer_id="ans-1",
            ),
            LLMUpdateRequirementDraft(
                id="req-unattested-ref",
                title="Podcast Section",
                description="Audio podcast feed.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="podcast",
                source_answer_id="ans-unattested",
            ),
        ],
        ambiguous_phrases=[
            LLMUpdateAmbiguousDraft(
                id="amb-1",
                phrase="modern",
                reason="Subjective aesthetic term.",
                clarification_needed="Share reference websites.",
                resolved=False,
            ),
            LLMUpdateAmbiguousDraft(
                id="amb-2",
                phrase="as soon as possible",
                reason="No concrete deadline.",
                clarification_needed="Provide target launch date.",
                resolved=True,
            ),
        ],
        missing_decisions=[
            LLMUpdateDecisionDraft(
                id="dec-1",
                topic="Page Count & Budget",
                details="Number of pages and budget.",
                impact=PriorityLevel.high,
                provenance="client_confirmed",
                source_answer_id="ans-1",
                resolution_note="5 pages, $1,500 budget, 3 weeks.",
            ),
            LLMUpdateDecisionDraft(
                id="dec-2",
                topic="Hosting Provider",
                details="Hosting provider not specified.",
                impact=PriorityLevel.medium,
                provenance="to_be_confirmed",
            ),
        ],
        deliverables=[
            LLMUpdateDeliverableDraft(
                id="del-1",
                title="5-Page Website",
                description="Complete 5-page responsive site.",
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="5 pages: Home, About, Services, Portfolio, and Contact",
                source_answer_id="ans-1",
            )
        ],
        questions=[
            LLMUpdateQuestionDraft(
                id="q-3",
                question="Do you already have copy and images for the 5 pages?",
                why_it_matters="Content readiness affects the 3-week launch.",
                priority=PriorityLevel.high,
                related_topic="Content",
                answered=False,
            )
        ],
    )

    monkeypatch.setattr(
        "app.services.update_pipeline.generate_update_draft",
        lambda _brief, _answers: mock_draft,
    )

    response = client.post(
        "/update",
        json={"current_brief": brief.model_dump(), "ai_consent_granted": True},
    )
    assert response.status_code == 200
    body = response.json()
    updated = body["brief"]

    # Immutability checks
    assert updated["id"] == brief.id
    assert updated["created_at"] == brief.created_at
    assert updated["updated_at"] != brief.updated_at
    assert updated["original_request"] == brief.original_request
    assert updated["freelancer_notes"] == brief.freelancer_notes
    assert len(updated["client_answers"]) == 2

    # Preserved manual edit & freelancer_proposed deliverable
    reqs_by_id = {r["id"]: r for r in updated["requirements"]}
    assert "req-manual" in reqs_by_id
    assert reqs_by_id["req-manual"]["is_manually_edited"] is True
    assert reqs_by_id["req-manual"]["description"] == "WCAG 2.1 AA compliance manually added by freelancer."

    delivs_by_id = {d["id"]: d for d in updated["deliverables"]}
    assert "del-fp" in delivs_by_id
    assert delivs_by_id["del-fp"]["provenance"] == "freelancer_proposed"

    # Verified client_confirmed upgrade
    assert reqs_by_id["req-2"]["provenance"] == "client_confirmed"
    assert reqs_by_id["req-2"]["evidence_match_type"] == "attested_answer"
    assert "Attested by freelancer (Email, 2026-01-02)" == reqs_by_id["req-2"]["attestation_note"]

    # Downgraded hallucinated quote & unattested answer reference
    assert reqs_by_id["req-hallucinated"]["provenance"] == "ai_suggestion"
    assert reqs_by_id["req-hallucinated"]["evidence_quote"] is None
    assert reqs_by_id["req-hallucinated"]["downgrade_reason"] is not None

    assert reqs_by_id["req-unattested-ref"]["provenance"] == "ai_suggestion"
    assert reqs_by_id["req-unattested-ref"]["source_answer_id"] is None
    assert reqs_by_id["req-unattested-ref"]["downgrade_reason"] is not None

    # Missing decisions
    decs_by_id = {d["id"]: d for d in updated["missing_decisions"]}
    assert decs_by_id["dec-1"]["provenance"] == "client_confirmed"
    assert decs_by_id["dec-2"]["provenance"] == "to_be_confirmed"

    # Ambiguous phrases
    ambs_by_id = {a["id"]: a for a in updated["ambiguous_phrases"]}
    assert ambs_by_id["amb-1"]["resolved"] is False
    assert ambs_by_id["amb-2"]["resolved"] is True

    # Questions: unanswered first, answered q-1 at the end
    questions = updated["questions"]
    assert questions[-1]["id"] == "q-1"
    assert questions[-1]["answered"] is True
    assert [q["priority_rank"] for q in questions] == [1, 2, 3]
    assert len(body["changes_summary"]) >= 3
