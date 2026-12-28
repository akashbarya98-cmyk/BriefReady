from types import SimpleNamespace

from fastapi.testclient import TestClient
from google.genai import errors as genai_errors

from app.main import app
from app.schemas import (
    AmbiguityType,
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
    RequirementStatus,
)
from app.services.evidence_verifier import enforce_analysis_authority
from app.services.gemini_client import (
    LLMAnalysisDraft,
    LLMDeliverableDraft,
    LLMRequirementDraft,
    LLMUpdateAmbiguousDraft,
    LLMUpdateDecisionDraft,
    LLMUpdateDraft,
    LLMUpdateRequirementDraft,
)

client = TestClient(app)


# --- Suite 1: Semantic Evidence Distortion ---


def test_negation_inversion_is_downgraded_while_valid_negation_is_preserved() -> None:
    source = "Build a static website with no user login and no database."
    draft = LLMAnalysisDraft(
        project_title="Static Website",
        project_summary="Static site without login or database.",
        requirements=[
            LLMRequirementDraft(
                title="User login required",
                description="Allow users to log into accounts.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="user login",
            ),
            LLMRequirementDraft(
                title="No user login required",
                description="Static site without user authentication.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="no user login",
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, source, ai_consent_granted=True)

    inverted = brief.requirements[0]
    assert inverted.provenance == ProvenanceStatus.ai_suggestion
    assert inverted.status == RequirementStatus.unclear
    assert inverted.evidence_quote is None
    assert inverted.evidence_match_type == EvidenceMatchType.none
    assert inverted.downgrade_reason is not None
    assert "polarity mismatch" in inverted.downgrade_reason.lower()

    valid_neg = brief.requirements[1]
    assert valid_neg.provenance == ProvenanceStatus.client_stated
    assert valid_neg.status == RequirementStatus.confirmed
    assert valid_neg.evidence_quote == "no user login"


def test_exclusion_inversion_on_deliverable_is_downgraded() -> None:
    source = "Hosting is already configured; do not include a blog."
    draft = LLMAnalysisDraft(
        project_title="Website",
        project_summary="Website without blog.",
        deliverables=[
            LLMDeliverableDraft(
                title="Blog setup",
                description="Deliver a full blog section.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="a blog",
            )
        ],
    )

    brief = enforce_analysis_authority(draft, source, ai_consent_granted=True)
    assert brief.deliverables[0].provenance == ProvenanceStatus.ai_suggestion
    assert brief.deliverables[0].evidence_quote is None


def test_hedging_distortion_forces_status_unclear() -> None:
    source = "We need a contact form and maybe a blog later if budget allows."
    draft = LLMAnalysisDraft(
        project_title="Website with Contact Form",
        project_summary="Contact form and optional blog.",
        requirements=[
            LLMRequirementDraft(
                title="Contact Form",
                description="Include a contact form.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="contact form",
            ),
            LLMRequirementDraft(
                title="Blog module",
                description="Add a blog section.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="a blog",
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, source, ai_consent_granted=True)
    assert brief.requirements[0].status == RequirementStatus.confirmed
    assert brief.requirements[1].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[1].status == RequirementStatus.unclear
    assert brief.requirements[1].downgrade_reason is not None
    assert "tentative/optional" in brief.requirements[1].downgrade_reason.lower()


# --- Suite 2: Contradiction Resolution (POST /update) ---


def test_update_resolves_contradiction_with_audit_trail(monkeypatch) -> None:
    contradictory_source = (
        "Build a super simple one-page static website with no user login and no database. "
        "Customers should be able to sign into their personal accounts to track past orders, "
        "save favorite products, and manage subscriptions. Keep it enterprise-grade with custom "
        "animations, budget is $300, and we need it live in 3 days."
    )
    resolution_answer = (
        "We do want customer accounts and a database; ignore the 'no login and no database' line. "
        "Drop custom animations and expand timeline to 3 weeks and budget to $1,800."
    )

    current = BriefDocument(
        id="brief-conflict",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        project_title="Conflicting Storefront",
        project_summary="Contains conflicting login and budget statements.",
        original_request=contradictory_source,
        requirements=[
            RequirementItem(
                id="req-1",
                title="No login and no database",
                description="Static site without login.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.unclear,
                evidence_quote="no user login and no database",
                evidence_match_type=EvidenceMatchType.verbatim,
            ),
            RequirementItem(
                id="req-manual",
                title="WCAG Contrast Compliance",
                description="Manually added accessibility rule.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.freelancer_proposed,
                status=RequirementStatus.unclear,
                is_manually_edited=True,
            ),
        ],
        ambiguous_phrases=[
            AmbiguousPhrase(
                id="amb-1",
                phrase="sign into their personal accounts",
                ambiguity_type=AmbiguityType.ambiguous_requirement,
                reason="Contradicts no login and no database.",
                clarification_needed="Confirm whether accounts and database are required.",
                resolved=False,
            )
        ],
        missing_decisions=[
            MissingDecision(
                id="dec-1",
                topic="Accounts & Database vs Static Site",
                details="Resolve login/database contradiction.",
                impact=PriorityLevel.high,
                provenance="to_be_confirmed",
            )
        ],
        deliverables=[
            DeliverableItem(
                id="del-fp",
                title="Discovery Wireframe",
                description="Proposed wireframe.",
                provenance=ProvenanceStatus.freelancer_proposed,
                included=True,
            )
        ],
        questions=[
            ClarificationQuestion(
                id="q-1",
                question="Should we include customer accounts and a database?",
                why_it_matters="Resolves architecture conflict.",
                priority=PriorityLevel.high,
                priority_rank=1,
                related_topic="Architecture",
                answered=False,
            )
        ],
        client_answers=[
            ClientAnswer(
                id="ans-1",
                question_id="q-1",
                question_text="Should we include customer accounts and a database?",
                answer_text=resolution_answer,
                attested_by_freelancer=True,
                source_channel="Email",
                attested_at="2026-01-02T12:00:00Z",
            )
        ],
        freelancer_notes="Keep checkout simple.",
        ai_consent_granted=True,
    )

    mock_update = LLMUpdateDraft(
        project_title="Customer Account Storefront",
        project_summary="Resolved to include customer accounts, database, $1,800 budget, 3-week timeline.",
        requirements=[
            LLMUpdateRequirementDraft(
                id="req-1",
                title="No login and no database (superseded)",
                description="Superseded original statement.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.unclear,
                evidence_quote="no user login and no database",
            ),
            LLMUpdateRequirementDraft(
                id="req-2",
                title="Customer Accounts & Database",
                description="Include customer accounts and database.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                status=RequirementStatus.confirmed,
                evidence_quote="We do want customer accounts and a database",
                source_answer_id="ans-1",
            ),
            LLMUpdateRequirementDraft(
                id="req-3",
                title="Updated Budget & Timeline",
                description="3 weeks timeline and $1,800 budget.",
                category=RequirementCategory.budget,
                provenance=ProvenanceStatus.client_confirmed,
                status=RequirementStatus.confirmed,
                evidence_quote="expand timeline to 3 weeks and budget to $1,800",
                source_answer_id="ans-1",
            ),
        ],
        ambiguous_phrases=[
            LLMUpdateAmbiguousDraft(
                id="amb-1",
                phrase="sign into their personal accounts",
                ambiguity_type=AmbiguityType.ambiguous_requirement,
                reason="Contradicts no login and no database.",
                clarification_needed="Confirm whether accounts and database are required.",
                resolved=True,
            )
        ],
        missing_decisions=[
            LLMUpdateDecisionDraft(
                id="dec-1",
                topic="Accounts & Database vs Static Site",
                details="Resolve login/database contradiction.",
                impact=PriorityLevel.high,
                provenance="client_confirmed",
                source_answer_id="ans-1",
                resolution_note="Client confirmed accounts and database are required; $1,800 / 3 weeks.",
            )
        ],
    )

    monkeypatch.setattr(
        "app.services.update_pipeline.generate_update_draft",
        lambda _brief, _answers: mock_update,
    )

    response = client.post(
        "/update",
        json={"current_brief": current.model_dump(), "ai_consent_granted": True},
    )
    assert response.status_code == 200
    body = response.json()
    updated = body["brief"]

    assert updated["original_request"] == contradictory_source
    reqs = {r["id"]: r for r in updated["requirements"]}
    assert reqs["req-1"]["status"] == "unclear"
    assert reqs["req-2"]["provenance"] == "client_confirmed"
    assert reqs["req-2"]["status"] == "confirmed"
    assert reqs["req-2"]["evidence_match_type"] == "attested_answer"
    assert "Attested by freelancer (Email, 2026-01-02)" == reqs["req-2"]["attestation_note"]
    assert reqs["req-3"]["provenance"] == "client_confirmed"
    assert reqs["req-manual"]["is_manually_edited"] is True

    assert updated["ambiguous_phrases"][0]["resolved"] is True
    assert updated["missing_decisions"][0]["provenance"] == "client_confirmed"
    assert updated["deliverables"][0]["id"] == "del-fp"
    assert len(body["changes_summary"]) >= 3


# --- Suite 3: Failure Handling (429, Malformed/Schema-Invalid, 503, Missing Key) ---


class _FakeClient:
    def __init__(self, behavior):
        self.models = SimpleNamespace(generate_content=behavior)


def test_analyze_all_models_429_returns_clean_429(monkeypatch) -> None:
    def behavior(**_kwargs):
        raise genai_errors.APIError(
            429,
            {"error": {"code": 429, "message": "RESOURCE_EXHAUSTED"}},
            None,
        )

    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr("app.services.gemini_client.GEMINI_API_KEY", "SECRET_KEY_XYZ")
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(behavior),
    )

    res = client.post(
        "/analyze",
        json={"original_request": "Build a modern website with contact form.", "ai_consent_granted": True},
    )
    assert res.status_code == 429
    detail = res.json()["detail"]
    assert "SECRET_KEY_XYZ" not in detail
    assert "quota" in detail.lower()


def test_analyze_malformed_and_schema_invalid_json_falls_back_and_returns_502(monkeypatch) -> None:
    called: list[str] = []

    def behavior(*, model: str, **_kwargs):
        called.append(model)
        if model == "gemini-3.5-flash":
            return SimpleNamespace(parsed=None, text="{broken json")
        return SimpleNamespace(parsed=None, text='{"wrong_field": 123}')

    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(behavior),
    )

    res = client.post(
        "/analyze",
        json={"original_request": "Build a modern website with contact form.", "ai_consent_granted": True},
    )
    assert res.status_code == 502
    assert called == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
    assert "invalid structured response" in res.json()["detail"].lower()


def test_analyze_503_and_missing_key_return_clean_503(monkeypatch) -> None:
    def behavior(**_kwargs):
        raise genai_errors.APIError(
            503,
            {"error": {"code": 503, "message": "UNAVAILABLE"}},
            None,
        )

    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: True)
    monkeypatch.setattr(
        "app.services.gemini_client.get_model_chain",
        lambda: ["gemini-3.5-flash", "gemini-3.5-flash-lite"],
    )
    monkeypatch.setattr(
        "app.services.gemini_client.genai.Client",
        lambda api_key: _FakeClient(behavior),
    )

    res_503 = client.post(
        "/analyze",
        json={"original_request": "Build a modern website with contact form.", "ai_consent_granted": True},
    )
    assert res_503.status_code == 503
    assert "unavailable" in res_503.json()["detail"].lower()

    monkeypatch.setattr("app.services.gemini_client.is_gemini_configured", lambda: False)
    res_unconfigured = client.post(
        "/analyze",
        json={"original_request": "Build a modern website with contact form.", "ai_consent_granted": True},
    )
    assert res_unconfigured.status_code == 503
    assert "not configured" in res_unconfigured.json()["detail"].lower()
