from app.schemas import (
    AmbiguityType,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
    RequirementStatus,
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

ARCHETYPE_A_DETAILED = (
    "We need a 4-page marketing website for Northstar Dental Clinic (Home, Services, About Us, Contact). "
    "Visitors should be able to view our 6 dental treatments, read doctor bios, and submit an appointment "
    "request form that emails bookings@northstardental.com. We already have our logo, brand colors (#1E3A8A "
    "and white), and all written text ready. Budget is $2,200 and we need it launched by February 15. "
    "Hosting is already set up on our existing account, so we only need the website files delivered."
)

ARCHETYPE_B_VAGUE = (
    "Hey, I run a small local fitness studio and want something online that feels fresh and makes things "
    "easier for our members. Nothing too complicated, just want it up quickly."
)

ARCHETYPE_C_CONTRADICTORY = (
    "Build a super simple one-page static website with no user login and no database. Customers should be "
    "able to sign into their personal accounts to track past orders, save favorite products, and manage "
    "subscriptions. Keep it enterprise-grade with custom animations, budget is $300, and we need it live in 3 days."
)


def test_archetype_a_detailed_preserves_explicit_facts_without_downgrades() -> None:
    draft = LLMAnalysisDraft(
        project_title="Northstar Dental Clinic Website",
        project_summary="4-page marketing website with appointment request form.",
        requirements=[
            LLMRequirementDraft(
                title="4-Page Marketing Website",
                description="Home, Services, About Us, Contact pages.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="4-page marketing website for Northstar Dental Clinic (Home, Services, About Us, Contact)",
            ),
            LLMRequirementDraft(
                title="6 Dental Treatments & Doctor Bios",
                description="Showcase 6 dental treatments and doctor bios.",
                category=RequirementCategory.content,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="view our 6 dental treatments, read doctor bios",
            ),
            LLMRequirementDraft(
                title="Appointment Request Form",
                description="Emails bookings@northstardental.com.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="submit an appointment request form that emails bookings@northstardental.com",
            ),
            LLMRequirementDraft(
                title="Budget & Launch Deadline",
                description="$2,200 budget, February 15 launch.",
                category=RequirementCategory.budget,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.confirmed,
                evidence_quote="Budget is $2,200 and we need it launched by February 15",
            ),
        ],
        deliverables=[
            LLMDeliverableDraft(
                title="Website Files Package",
                description="Deliver website files for existing hosting.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="website files delivered",
            )
        ],
    )

    brief = enforce_analysis_authority(draft, ARCHETYPE_A_DETAILED, ai_consent_granted=True)
    assert brief.original_request == ARCHETYPE_A_DETAILED
    assert len(brief.requirements) == 4
    assert all(
        r.provenance == ProvenanceStatus.client_stated
        and r.status == RequirementStatus.confirmed
        and r.downgrade_reason is None
        for r in brief.requirements
    )
    assert brief.deliverables[0].provenance == ProvenanceStatus.client_stated


def test_archetype_b_vague_downgrades_inferred_features() -> None:
    draft = LLMAnalysisDraft(
        project_title="Fitness Studio Website",
        project_summary="Simple online presence for a local fitness studio.",
        requirements=[
            LLMRequirementDraft(
                title="Online Presence",
                description="Something online for studio members.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="something online",
            ),
            LLMRequirementDraft(
                title="Class Booking & Stripe Payments",
                description="Allow members to book classes and pay via Stripe.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="book classes and pay via Stripe",
            ),
        ],
        ambiguous_phrases=[
            LLMAmbiguousPhraseDraft(
                phrase="feels fresh",
                ambiguity_type=AmbiguityType.vague_expression,
                reason="Subjective visual preference.",
                clarification_needed="Share 2-3 reference websites.",
            ),
            LLMAmbiguousPhraseDraft(
                phrase="makes things easier for our members",
                ambiguity_type=AmbiguityType.ambiguous_requirement,
                reason="Does not specify which member workflows to build.",
                clarification_needed="List top member actions needed.",
            ),
        ],
        missing_decisions=[
            LLMMissingDecisionDraft(
                topic="Core Features",
                details="Unclear whether booking, schedules, or accounts are needed.",
                impact=PriorityLevel.high,
            )
        ],
    )

    brief = enforce_analysis_authority(draft, ARCHETYPE_B_VAGUE, ai_consent_granted=True)
    assert brief.requirements[0].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[1].provenance == ProvenanceStatus.ai_suggestion
    assert brief.requirements[1].status == RequirementStatus.unclear
    assert brief.requirements[1].downgrade_reason is not None
    assert [a.phrase for a in brief.ambiguous_phrases] == [
        "feels fresh",
        "makes things easier for our members",
    ]
    assert brief.missing_decisions[0].provenance == "to_be_confirmed"


def test_archetype_c_contradictory_preserves_both_sides_as_unclear() -> None:
    draft = LLMAnalysisDraft(
        project_title="Conflicting Static Site vs Customer Portal",
        project_summary="Contains contradictory constraints.",
        requirements=[
            LLMRequirementDraft(
                title="One-Page Static Website (No Login/DB)",
                description="Static site with no login and no database.",
                category=RequirementCategory.constraint,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.unclear,
                evidence_quote="one-page static website with no user login and no database",
            ),
            LLMRequirementDraft(
                title="Customer Accounts, Orders & Subscriptions",
                description="Sign in to track orders, save favorites, manage subscriptions.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                status=RequirementStatus.unclear,
                evidence_quote="sign into their personal accounts to track past orders, save favorite products, and manage subscriptions",
            ),
        ],
        questions=[
            LLMQuestionDraft(
                question="Should we build a static one-page site without login, or an authenticated portal with accounts and subscriptions?",
                why_it_matters="Resolves the direct contradiction between no login/database and personal accounts.",
                priority=PriorityLevel.high,
                related_topic="Architecture Conflict",
            ),
            LLMQuestionDraft(
                question="Given the $300 budget and 3-day timeline, which scope should be prioritized?",
                why_it_matters="Enterprise-grade animations and account features exceed $300 / 3 days.",
                priority=PriorityLevel.high,
                related_topic="Budget & Timeline Conflict",
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, ARCHETYPE_C_CONTRADICTORY, ai_consent_granted=True)
    assert len(brief.requirements) == 2
    for req in brief.requirements:
        assert req.provenance == ProvenanceStatus.client_stated
        assert req.status == RequirementStatus.unclear
        assert req.evidence_quote is not None

    assert [q.priority for q in brief.questions] == [PriorityLevel.high, PriorityLevel.high]
    assert [q.priority_rank for q in brief.questions] == [1, 2]
