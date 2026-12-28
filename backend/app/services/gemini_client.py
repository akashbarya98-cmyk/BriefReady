import json
import logging
from typing import Literal, Optional, TypeVar

from fastapi import HTTPException, status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import GEMINI_API_KEY, get_model_chain, is_gemini_configured
from app.schemas import (
    AmbiguityType,
    BriefDocument,
    ClientAnswer,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
    RequirementStatus,
)

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMRequirementDraft(BaseModel):
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    status: Optional[RequirementStatus] = None
    evidence_quote: Optional[str] = None


class LLMAmbiguousPhraseDraft(BaseModel):
    phrase: str
    ambiguity_type: AmbiguityType = AmbiguityType.vague_expression
    reason: str
    clarification_needed: str


class LLMMissingDecisionDraft(BaseModel):
    topic: str
    details: str
    impact: PriorityLevel


class LLMDeliverableDraft(BaseModel):
    title: str
    description: str
    provenance: ProvenanceStatus
    evidence_quote: Optional[str] = None


class LLMQuestionDraft(BaseModel):
    question: str
    why_it_matters: str
    priority: PriorityLevel
    related_topic: str


class LLMAnalysisDraft(BaseModel):
    project_title: str
    project_summary: str
    requirements: list[LLMRequirementDraft] = Field(default_factory=list)
    ambiguous_phrases: list[LLMAmbiguousPhraseDraft] = Field(default_factory=list)
    missing_decisions: list[LLMMissingDecisionDraft] = Field(default_factory=list)
    deliverables: list[LLMDeliverableDraft] = Field(default_factory=list)
    questions: list[LLMQuestionDraft] = Field(default_factory=list)


class LLMUpdateRequirementDraft(BaseModel):
    id: Optional[str] = None
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    status: Optional[RequirementStatus] = None
    evidence_quote: Optional[str] = None
    source_answer_id: Optional[str] = None


class LLMUpdateAmbiguousDraft(BaseModel):
    id: Optional[str] = None
    phrase: str
    ambiguity_type: AmbiguityType = AmbiguityType.vague_expression
    reason: str
    clarification_needed: str
    resolved: bool = False


class LLMUpdateDecisionDraft(BaseModel):
    id: Optional[str] = None
    topic: str
    details: str
    impact: PriorityLevel
    provenance: Literal["to_be_confirmed", "client_confirmed", "freelancer_proposed"] = (
        "to_be_confirmed"
    )
    source_answer_id: Optional[str] = None
    resolution_note: Optional[str] = None


class LLMUpdateDeliverableDraft(BaseModel):
    id: Optional[str] = None
    title: str
    description: str
    provenance: ProvenanceStatus
    evidence_quote: Optional[str] = None
    source_answer_id: Optional[str] = None


class LLMUpdateQuestionDraft(BaseModel):
    id: Optional[str] = None
    question: str
    why_it_matters: str
    priority: PriorityLevel
    related_topic: str
    answered: bool = False


class LLMUpdateDraft(BaseModel):
    project_title: str
    project_summary: str
    requirements: list[LLMUpdateRequirementDraft] = Field(default_factory=list)
    ambiguous_phrases: list[LLMUpdateAmbiguousDraft] = Field(default_factory=list)
    missing_decisions: list[LLMUpdateDecisionDraft] = Field(default_factory=list)
    deliverables: list[LLMUpdateDeliverableDraft] = Field(default_factory=list)
    questions: list[LLMUpdateQuestionDraft] = Field(default_factory=list)


_SYSTEM_INSTRUCTION = """You are a senior freelance web & software scoping analyst.
Your job is to turn a raw, unstructured client request into a structured, factual scoping draft.

STRICT RULES:
1. Requirements & Contradictions:
   - Mark a requirement as "client_stated" ONLY if it is explicitly backed by the client's text, and provide an exact verbatim "evidence_quote" copied character-for-character (never paraphrased) from the client request.
   - Never assign "client_confirmed" or "freelancer_proposed".
   - NEVER classify an AI inference as "client_stated" just because it is technically reasonable (e.g., inferring user accounts, databases, auth, or hosting when unmentioned).
   - If you recommend a helpful standard requirement not stated by the client, mark its provenance as "ai_suggestion" with status="unclear" and evidence_quote = null.
   - CONTRADICTORY REQUIREMENTS: If the client's request contains conflicting statements (e.g., "no login and no database" alongside "sign into personal accounts", or "enterprise-grade" alongside "$300 / 3 days"), NEVER silently resolve the conflict or drop either side. Preserve BOTH conflicting requirements as "client_stated" with their exact verbatim "evidence_quote"s AND explicitly set status="unclear" on both conflicting requirements, surface the conflict in "ambiguous_phrases" and "missing_decisions", and prioritize "high"-impact conflict-resolution questions.
2. Never fabricate details & 4-Category Separation:
   - Do NOT invent pages, copywriting ownership, hosting, domain, branding assets, third-party integrations, budgets, or deadlines.
   - For DETAILED requests, NEVER ask in "missing_decisions" or "questions" for facts already explicitly stated in the request (such as budget, deadline, page list, or copy ownership when already provided).
   - Unspecified essentials (missing details like accounts, saving data, due dates, design, timeline, budget when unstated) go ONLY into "missing_decisions" with impact ("high", "medium", or "low") — NOT into "ambiguous_phrases".
   - Clear non-conflicting explicit requirements go into "requirements" as "client_stated" with status="confirmed" and verbatim "evidence_quote".
3. Ambiguous phrases (focused short spans only):
   - Quote ONLY focused, short ambiguous substrings directly character-for-character from the client request — NEVER quote an entire sentence when only one phrase is ambiguous.
   - Classify each item's "ambiguity_type" accurately:
     * "vague_expression": subjective words/phrases like "simple", "modern", "quickly", "as soon as possible", "reasonable".
     * "ambiguous_requirement": phrases with multiple possible technical or product interpretations (e.g., "our AI", "to-do list", "book sessions", "pay online").
   - Explain why the phrase creates scope risk ("reason") and the specific decision/question needed to resolve it ("clarification_needed").
4. Deliverables:
   - Mark ONLY deliverables explicitly requested by the client as "client_stated" with a verbatim "evidence_quote".
   - Mark reasonable optional or recommended deliverables as "ai_suggestion" with evidence_quote = null.
   - STRICT RULE: Do NOT automatically add implementation/ops commitments (source-code handover, hosting/domain configuration, CI/CD, database setup, or third-party AI API integration) as "client_stated" commitments unless explicitly requested by the client.
5. Clarification questions (Vendor-Neutral & Non-Repetitive):
   - Generate 5 to 8 concise, non-overlapping, high-impact questions that map directly to actual missing decisions or ambiguous phrases in this specific request.
   - Prioritize accurately ("high", "medium", or "low") with a clear "why_it_matters" explanation and "related_topic".
   - STRICT VENDOR/STACK NEUTRALITY RULE: Never assume or mention any specific vendor, framework, database, auth provider, payment gateway, or hosting/cloud provider (e.g., React, Supabase, Firebase, Stripe, AWS, OpenAI, Vercel) unless the client explicitly named it in the request.
6. Title & Summary:
   - Keep "project_title" concise.
   - Keep "project_summary" strictly factual to what was stated, explicitly noting key gaps rather than inventing them.
"""

_UPDATE_SYSTEM_INSTRUCTION = """You are a senior freelance web & software scoping analyst updating an existing project brief after receiving freelancer-attested client answers.

STRICT RULES:
1. Grounding & Provenance:
   - Use ONLY facts from the immutable "original_request" (for "client_stated" items) and the provided attested "client_answers" (for "client_confirmed" items).
   - Whenever you mark a requirement or deliverable as "client_confirmed", you MUST set "source_answer_id" to the exact ID of the attested client answer and copy an exact verbatim "evidence_quote" character-for-character from that answer's "answer_text".
   - Never emit "freelancer_proposed" on any new or AI-updated item.
   - Never invent missing facts, budgets, timelines, or technical details, and remain strictly vendor/stack neutral unless a vendor is named in the original request or an attested answer.
2. Resolving Gaps & Contradictions:
   - Resolve "missing_decisions" (set provenance="client_confirmed", "source_answer_id", and "resolution_note") ONLY when directly answered by an attested client answer; leave anything still unanswered as "to_be_confirmed".
   - Set "resolved": true on "ambiguous_phrases" ONLY when directly clarified by an attested client answer; otherwise keep "resolved": false.
   - CONTRADICTION AUDIT TRAIL: When an attested answer resolves a contradiction from the original request, mark the newly chosen decision as "client_confirmed" (status="confirmed") with its quote from the attested answer, and do NOT rewrite superseded "client_stated" items into fake quotes — keep any superseded original "client_stated" item clearly marked status="unclear" with its original quote intact.
3. Stability & New Items:
   - Keep existing item IDs stable where items correspond to previous items.
   - Add clean new requirements, deliverables, or non-repetitive follow-up questions only when attested answers introduce new confirmed scope or expose a new gap.
"""


def _classify_api_error(exc: genai_errors.APIError) -> tuple[bool, str]:
    """Return (should_fallback, category) where category is 'quota', 'unavailable', 'not_found', or 'other'."""
    code = getattr(exc, "code", None)
    upper_msg = str(exc).upper()
    if code == 429 or "RESOURCE_EXHAUSTED" in upper_msg:
        return True, "quota"
    if code in (500, 503) or "UNAVAILABLE" in upper_msg:
        return True, "unavailable"
    if code == 404 or "NOT_FOUND" in upper_msg:
        return True, "not_found"
    return False, "other"


def _call_gemini_structured(
    contents: str,
    system_instruction: str,
    response_schema: type[T],
) -> T:
    """Call Gemini structured output with automatic model-chain fallback and failure hardening."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API is not configured. Set a valid GEMINI_API_KEY in backend/.env.",
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    model_chain = get_model_chain()
    saw_quota_error = False
    saw_unavailable_error = False
    saw_malformed_error = False

    for model_name in model_chain:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", None)
            should_fallback, category = _classify_api_error(exc)
            if category == "quota":
                saw_quota_error = True
            elif category == "unavailable":
                saw_unavailable_error = True
            if should_fallback:
                logger.warning(
                    "Gemini model '%s' unavailable (%s, status=%s); falling back to next model.",
                    model_name,
                    category,
                    code or "unknown",
                )
                continue
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini API request failed (status {code or 'unknown'}).",
            ) from exc
        except Exception:
            saw_unavailable_error = True
            logger.warning(
                "Gemini model '%s' raised a connection/transport error; falling back to next model.",
                model_name,
            )
            continue

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_schema):
            return parsed

        raw_text = getattr(response, "text", None)
        if not raw_text:
            saw_malformed_error = True
            logger.warning(
                "Gemini model '%s' returned an empty response; falling back to next model.",
                model_name,
            )
            continue

        try:
            return response_schema.model_validate_json(raw_text)
        except (ValidationError, json.JSONDecodeError, ValueError):
            saw_malformed_error = True
            logger.warning(
                "Gemini model '%s' returned malformed/schema-invalid JSON; falling back to next model.",
                model_name,
            )
            continue

    if saw_quota_error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI analysis quota is temporarily busy across available models. Please wait a moment and try again.",
        )
    if saw_unavailable_error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI analysis service is temporarily unavailable. Please try again in a moment.",
        )
    if saw_malformed_error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI returned an invalid structured response. Please retry your analysis.",
        )
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="All configured Gemini models failed to respond. Please try again.",
    )


def generate_analysis_draft(original_request: str) -> LLMAnalysisDraft:
    """Call Gemini structured output to produce an initial scoping draft."""
    return _call_gemini_structured(
        contents=f"Analyze the following raw client request:\n\n{original_request}",
        system_instruction=_SYSTEM_INSTRUCTION,
        response_schema=LLMAnalysisDraft,
    )


def generate_update_draft(
    current_brief: BriefDocument,
    attested_answers: list[ClientAnswer],
) -> LLMUpdateDraft:
    """Call Gemini structured output to update a brief using attested client answers."""
    payload = {
        "original_request": current_brief.original_request,
        "current_brief": {
            "project_title": current_brief.project_title,
            "project_summary": current_brief.project_summary,
            "requirements": [r.model_dump() for r in current_brief.requirements],
            "ambiguous_phrases": [a.model_dump() for a in current_brief.ambiguous_phrases],
            "missing_decisions": [d.model_dump() for d in current_brief.missing_decisions],
            "deliverables": [d.model_dump() for d in current_brief.deliverables],
            "questions": [q.model_dump() for q in current_brief.questions],
        },
        "attested_client_answers": [
            {
                "id": ans.id,
                "question_id": ans.question_id,
                "question_text": ans.question_text,
                "answer_text": ans.answer_text,
                "source_channel": ans.source_channel,
            }
            for ans in attested_answers
        ],
    }
    return _call_gemini_structured(
        contents=(
            "Update the scoping brief using the original request and attested client answers:\n\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
        ),
        system_instruction=_UPDATE_SYSTEM_INSTRUCTION,
        response_schema=LLMUpdateDraft,
    )
