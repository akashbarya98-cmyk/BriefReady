import json
import time
from typing import Literal, Optional, TypeVar

from fastapi import HTTPException, status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import GEMINI_API_KEY, GEMINI_MODEL, is_gemini_configured
from app.schemas import (
    BriefDocument,
    ClientAnswer,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
)

T = TypeVar("T", bound=BaseModel)


class LLMRequirementDraft(BaseModel):
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    evidence_quote: Optional[str] = None


class LLMAmbiguousPhraseDraft(BaseModel):
    phrase: str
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
    evidence_quote: Optional[str] = None
    source_answer_id: Optional[str] = None


class LLMUpdateAmbiguousDraft(BaseModel):
    id: Optional[str] = None
    phrase: str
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
1. Requirements:
   - Mark a requirement as "client_stated" ONLY if it is explicitly backed by the client's text, and provide an exact verbatim "evidence_quote" copied character-for-character from the client request.
   - Never assign "client_confirmed" or "freelancer_proposed".
   - If you recommend a helpful standard requirement not stated by the client, mark its provenance as "ai_suggestion" with evidence_quote = null.
2. Never fabricate details:
   - Do NOT invent pages, copywriting ownership, hosting, domain, branding assets, third-party integrations, budgets, or deadlines.
   - Put unspecified project essentials into "missing_decisions" with impact ("high", "medium", or "low").
3. Ambiguous phrases:
   - Quote vague or subjective phrases directly character-for-character from the client request (e.g., "modern", "as soon as possible", "simple", "user-friendly") in "ambiguous_phrases", explaining why they create scope risk and what clarification is needed.
4. Deliverables:
   - Provide a practical deliverables checklist. Mark deliverables explicitly requested by the client as "client_stated" with a verbatim "evidence_quote", and recommended standard/scoping deliverables as "ai_suggestion" with evidence_quote = null.
5. Clarification questions:
   - Generate 5 to 8 concise, high-impact questions for the freelancer to send to the client, each with "why_it_matters", "priority" ("high", "medium", or "low"), and "related_topic".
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
   - Never invent missing facts, budgets, timelines, or technical details.
2. Resolving Gaps:
   - Resolve "missing_decisions" (set provenance="client_confirmed", "source_answer_id", and "resolution_note") ONLY when directly answered by an attested client answer; leave anything still unanswered as "to_be_confirmed".
   - Set "resolved": true on "ambiguous_phrases" ONLY when directly clarified by an attested client answer; otherwise keep "resolved": false.
3. Stability & New Items:
   - Keep existing item IDs stable where items correspond to previous items.
   - Add clean new requirements, deliverables, or follow-up questions only when attested answers introduce new confirmed scope or expose a new gap.
"""


def _call_gemini_structured(
    contents: str,
    system_instruction: str,
    response_schema: type[T],
) -> T:
    """Call Gemini structured output with consistent error handling."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API is not configured. Set a valid GEMINI_API_KEY in backend/.env.",
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    last_exc: Exception | None = None
    response = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )
            last_exc = None
            break
        except genai_errors.APIError as exc:
            last_exc = exc
            code = getattr(exc, "code", None)
            if code in (500, 503) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            if code == 429:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Gemini API rate limit exceeded. Please wait and try again.",
                ) from exc
            if code == 503:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Gemini model is temporarily experiencing high demand. Please retry in a few seconds.",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini API request failed (status {code or 'unknown'}).",
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to communicate with Gemini API.",
            ) from exc

    if response is None and last_exc is not None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to communicate with Gemini API.",
        ) from last_exc

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, response_schema):
        return parsed

    raw_text = getattr(response, "text", None)
    if not raw_text:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API returned an empty response.",
        )

    try:
        return response_schema.model_validate_json(raw_text)
    except (ValidationError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API returned invalid structured JSON.",
        ) from exc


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
