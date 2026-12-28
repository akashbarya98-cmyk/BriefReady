from app.schemas import (
    AmbiguityType,
    BriefDocument,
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
from app.services.evidence_verifier import (
    enforce_analysis_authority,
    enforce_update_authority,
)
from app.services.gemini_client import (
    LLMAmbiguousPhraseDraft,
    LLMAnalysisDraft,
    LLMDeliverableDraft,
    LLMMissingDecisionDraft,
    LLMQuestionDraft,
    LLMRequirementDraft,
    LLMUpdateDraft,
    LLMUpdateRequirementDraft,
)

BENCHMARK_REQUEST = (
    "I just want a website where users can give a task and our AI makes that into a to-do list."
)


def test_benchmark_todo_request_classification_ambiguity_and_dedup() -> None:
    draft = LLMAnalysisDraft(
        project_title="AI Task-to-Todo Website",
        project_summary="Web app where users input a task and an AI converts it into a to-do list.",
        requirements=[
            LLMRequirementDraft(
                title="Web Interface",
                description="Provide a website for users.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="website",
            ),
            LLMRequirementDraft(
                title="Task Input",
                description="Allow users to submit a task.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="users can give a task",
            ),
            LLMRequirementDraft(
                title="AI To-Do List Generation",
                description="Convert user task into a to-do list via AI.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="AI makes that into a to-do list",
            ),
            LLMRequirementDraft(
                title="User Authentication with Google",
                description="OAuth login with Google accounts.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="Google OAuth login",
            ),
            LLMRequirementDraft(
                title="PostgreSQL Database",
                description="Store tasks in PostgreSQL.",
                category=RequirementCategory.technical,
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="PostgreSQL database",
            ),
        ],
        ambiguous_phrases=[
            LLMAmbiguousPhraseDraft(
                phrase="our AI",
                ambiguity_type=AmbiguityType.ambiguous_requirement,
                reason="Unclear whether an existing AI model/endpoint exists or needs integration.",
                clarification_needed="Do you already have an AI service/API, or should one be selected?",
            ),
            LLMAmbiguousPhraseDraft(
                phrase="to-do list",
                ambiguity_type=AmbiguityType.ambiguous_requirement,
                reason="Unclear structure (subtasks, checkboxes, priorities, due dates).",
                clarification_needed="What fields or actions should each to-do item support?",
            ),
            LLMAmbiguousPhraseDraft(
                phrase="I just want a website where users can give a task and our AI makes that into a to-do list.",
                ambiguity_type=AmbiguityType.vague_expression,
                reason="Lazy whole-sentence quote.",
                clarification_needed="Clarify everything.",
            ),
        ],
        missing_decisions=[
            LLMMissingDecisionDraft(
                topic="User Accounts & Persistence",
                details="Whether users need accounts or if lists should be saved across sessions.",
                impact=PriorityLevel.high,
            ),
            LLMMissingDecisionDraft(
                topic="Timeline & Budget",
                details="No target launch date or budget provided.",
                impact=PriorityLevel.high,
            ),
        ],
        deliverables=[
            LLMDeliverableDraft(
                title="Task-to-Todo Web App",
                description="Interactive website for turning tasks into to-do lists.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="website",
            ),
            LLMDeliverableDraft(
                title="Hosting Configuration",
                description="Cloud hosting and DNS setup.",
                provenance=ProvenanceStatus.client_stated,
                evidence_quote="cloud hosting setup",
            ),
        ],
        questions=[
            LLMQuestionDraft(
                question="Do you already have an existing AI service, or do we need to integrate one?",
                why_it_matters="Determines AI architecture and API costs.",
                priority=PriorityLevel.high,
                related_topic="AI Integration",
            ),
            LLMQuestionDraft(
                question="Do you already have an existing AI service or do we need to integrate one?",
                why_it_matters="Duplicate phrasing should be removed.",
                priority=PriorityLevel.medium,
                related_topic="AI Integration",
            ),
            LLMQuestionDraft(
                question="What is your target launch timeline?",
                why_it_matters="Sets delivery schedule.",
                priority=PriorityLevel.low,
                related_topic="Timeline",
            ),
        ],
    )

    brief = enforce_analysis_authority(draft, BENCHMARK_REQUEST, ai_consent_granted=True)

    # 1. Verified client_stated requirements have status == confirmed
    assert brief.requirements[0].provenance == ProvenanceStatus.client_stated
    assert brief.requirements[0].status == RequirementStatus.confirmed
    assert brief.requirements[1].status == RequirementStatus.confirmed
    assert brief.requirements[2].status == RequirementStatus.confirmed

    # 2. Hallucinated inferred requirements are downgraded with status == unclear
    for inferred in brief.requirements[3:]:
        assert inferred.provenance == ProvenanceStatus.ai_suggestion
        assert inferred.status == RequirementStatus.unclear
        assert inferred.evidence_quote is None
        assert inferred.downgrade_reason is not None

    # 3. Focused ambiguous spans kept with ambiguity_type; lazy whole-sentence rejected
    assert [a.phrase for a in brief.ambiguous_phrases] == ["our AI", "to-do list"]
    assert all(
        a.ambiguity_type == AmbiguityType.ambiguous_requirement
        for a in brief.ambiguous_phrases
    )

    # 4. Missing decisions remain to_be_confirmed
    assert all(d.provenance == "to_be_confirmed" for d in brief.missing_decisions)

    # 5. Hallucinated deliverable downgraded to ai_suggestion
    assert brief.deliverables[0].provenance == ProvenanceStatus.client_stated
    assert brief.deliverables[1].provenance == ProvenanceStatus.ai_suggestion
    assert brief.deliverables[1].evidence_quote is None

    # 6. Duplicate question removed and ranked high -> low
    assert len(brief.questions) == 2
    assert [q.priority for q in brief.questions] == [PriorityLevel.high, PriorityLevel.low]
    assert [q.priority_rank for q in brief.questions] == [1, 2]


def test_update_preserves_previously_confirmed_items_and_manual_edits() -> None:
    current = BriefDocument(
        id="brief-preserve",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        project_title="AI Todo App",
        project_summary="Summary",
        original_request=BENCHMARK_REQUEST,
        requirements=[
            RequirementItem(
                id="req-prev-confirmed",
                title="No User Accounts Needed",
                description="Works anonymously without login.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                status=RequirementStatus.confirmed,
                evidence_quote="No login needed",
                evidence_match_type=EvidenceMatchType.attested_answer,
                attestation_note="Attested by freelancer (Email, 2026-01-02)",
                source_answer_id="ans-1",
            ),
            RequirementItem(
                id="req-manual",
                title="Mobile-First Layout",
                description="Manually added by freelancer.",
                category=RequirementCategory.design,
                provenance=ProvenanceStatus.freelancer_proposed,
                status=RequirementStatus.unclear,
                is_manually_edited=True,
            ),
        ],
        ambiguous_phrases=[],
        missing_decisions=[
            MissingDecision(
                id="dec-confirmed",
                topic="Accounts",
                details="Whether login is needed.",
                impact=PriorityLevel.high,
                provenance="client_confirmed",
                resolution_note="Anonymous access only.",
            )
        ],
        deliverables=[
            DeliverableItem(
                id="del-confirmed",
                title="Anonymous Web UI",
                description="Confirmed in earlier round.",
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="No login needed",
                included=True,
            )
        ],
        questions=[],
        client_answers=[
            ClientAnswer(
                id="ans-1",
                question_id=None,
                question_text="Login?",
                answer_text="No login needed.",
                attested_by_freelancer=True,
                source_channel="Email",
                attested_at="2026-01-02T00:00:00Z",
            ),
            ClientAnswer(
                id="ans-2",
                question_id=None,
                question_text="Export?",
                answer_text="Users should be able to copy the generated list.",
                attested_by_freelancer=True,
                source_channel="WhatsApp",
                attested_at="2026-01-03T00:00:00Z",
            ),
        ],
        freelancer_notes="Keep UI ultra clean.",
        ai_consent_granted=True,
    )

    # Simulate LLM omitting previously confirmed items in its update draft
    draft = LLMUpdateDraft(
        project_title="AI Todo App",
        project_summary="Updated summary.",
        requirements=[
            LLMUpdateRequirementDraft(
                id="req-new",
                title="Copy Generated List",
                description="Users can copy the generated to-do list.",
                category=RequirementCategory.functional,
                provenance=ProvenanceStatus.client_confirmed,
                evidence_quote="copy the generated list",
                source_answer_id="ans-2",
            )
        ],
    )

    updated, _summary = enforce_update_authority(
        draft, current, ai_consent_granted=True
    )

    req_ids = {r.id for r in updated.requirements}
    assert "req-prev-confirmed" in req_ids
    assert "req-manual" in req_ids
    assert "req-new" in req_ids

    dec_ids = {d.id for d in updated.missing_decisions}
    assert "dec-confirmed" in dec_ids

    del_ids = {d.id for d in updated.deliverables}
    assert "del-confirmed" in del_ids
