from app.schemas import (
    EvidenceMatchType,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
)
from app.services.evidence_verifier import enforce_analysis_authority
from app.services.gemini_client import (
    LLMAmbiguousPhraseDraft,
    LLMAnalysisDraft,
    LLMDeliverableDraft,
    LLMMissingDecisionDraft,
    LLMQuestionDraft,
    LLMRequirementDraft,
)


def test_verbatim_and_normalized_quotes_stay_client_stated() -> None:
    original = "We need a “modern” landing page with a Contact Form — fast!"
    draft = LLMAnalysisDraft(
        project_title="Landing Page",
        project_summary="Client requested a landing page.",
        requirements=[
            LLMRequirementDraft(
                title="Landing Page",
                description="Build a landing page.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="landing page",
            ),
            LLMRequirementDraft(
                title="Contact Form",
                description="Include a contact form.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="contact form",
            ),
            LLMRequirementDraft(
                title="Smart Punctuation Match",
                description="Modern styling.",
                category=RequirementCategory.design,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote='"modern" landing page with a Contact Form - fast',
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, original, ai_consent_granted=True)

    assert brief.original_request == original
    assert brief.requirements[0].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[0].evidence_match_type == EvidenceMatchType.verbatim
    assert brief.requirements[0].evidence_quote == "landing page"

    assert brief.requirements[1].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[1].evidence_match_type == EvidenceMatchType.verbatim
    assert brief.requirements[1].evidence_quote == "Contact Form"

    assert brief.requirements[2].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[2].evidence_match_type == EvidenceMatchType.normalized


def test_hallucinated_quote_and_disallowed_provenance_are_downgraded() -> None:
    original = "Build a simple bakery website with a menu page."
    draft = LLMAnalysisDraft(
        project_title="Bakery Website",
        project_summary="Bakery site with menu.",
        requirements=[
            LLMRequirementDraft(
                title="Online Payments",
                description="Accept Stripe checkout.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="Accept Stripe checkout",
            ),
            LLMRequirementDraft(
                title="Client Confirmed Hosting",
                description="Host on Vercel.",
                category=RequirementCategory.technical,
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="bakery website",
            ),
            LLMRequirementDraft(
                title="Freelancer Proposed SEO",
                description="Add SEO metadata.",
                category=RequirementCategory.technical,
                provenance=ProvenanceStatus.freelancer_proposed,
                evidence_quote=None,
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, original, ai_consent_granted=True)

    for req in brief.requirements:
        assert req.provenance == ProvenanceStatus.ai_suggestion
        assert req.evidence_quote is None
        assert req.evidence_match_type == EvidenceMatchType.none
        assert req.downgrade_reason is not None and len(req.downgrade_reason) > 0


def test_hallucinated_ambiguous_phrases_filtered_and_deliverables_verified() -> None:
    original = "Build a modern business website with a contact form."
    draft = LLMAnalysisDraft(
        project_title="Business Website",
        project_summary="Business site.",
        ambiguous_phrases=[
            LLMAmbiguousPhraseDraft(
                phrase="modern",
                reason="Subjective aesthetic term.",
                clarification_needed="Share 2-3 reference sites.",
            ),
            LLMAmbiguousPhraseDraft(
                phrase="enterprise-grade scalability",
                reason="Not in source.",
                clarification_needed="Clarify traffic expectations.",
            ),
        ],
        missing_decisions=[
            LLMMissingDecisionDraft(
                topic="Hosting",
                details="No hosting provider specified.",
                impact=PriorityLevel.medium,
            )
        ],
        deliverables=[
            LLMDeliverableDraft(
                title="Contact Form",
                description="Working contact form.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="contact form",
            ),
            LLMDeliverableDraft(
                title="CMS Integration",
                description="Headless CMS setup.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="headless CMS",
            ),
        ],
        questions=[
            LLMQuestionDraft(
                question="What is your target launch date?",
                why_it_matters="Sets sprint schedule.",
                priority=PriorityLevel.low,
                related_topic="Timeline",
            ),
            LLMQuestionDraft(
                question="Who provides copy and images?",
                why_it_matters="Blocks page build.",
                priority=PriorityLevel.high,
                related_topic="Content",
            ),
            LLMQuestionDraft(
                question="Do you have brand guidelines?",
                why_it_matters="Guides visual design.",
                priority=PriorityLevel.medium,
                related_topic="Design",
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, original, ai_consent_granted=True)

    assert len(brief.ambiguous_phrases) == 1
    assert brief.ambiguous_phrases[0].id == "amb-1"
    assert brief.ambiguous_phrases[0].phrase == "modern"

    assert brief.missing_decisions[0].provenance == "to_be_confirmed"

    assert brief.deliverables[0].provenance == ProvenanceStatus.client_stated
    assert brief.deliverables[0].evidence_quote == "contact form"
    assert brief.deliverables[1].provenance == ProvenanceStatus.ai_suggestion
    assert brief.deliverables[1].evidence_quote is None

    assert [q.priority for q in brief.questions] == [
        PriorityLevel.high,
        PriorityLevel.medium,
        PriorityLevel.low,
    ]
    assert [q.priority_rank for q in brief.questions] == [1, 2, 3]
    assert [q.id for q in brief.questions] == ["q-1", "q-2", "q-3"]
