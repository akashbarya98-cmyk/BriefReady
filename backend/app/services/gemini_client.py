import json
from typing import Optional

from fastapi import HTTPException, status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import GEMINI_API_KEY, GEMINI_MODEL, is_gemini_configured
from app.schemas import (
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
)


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


def generate_analysis_draft(original_request: str) -> LLMAnalysisDraft:
    """Call Gemini structured output to produce an initial scoping draft."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API is not configured. Set a valid GEMINI_API_KEY in backend/.env.",
        )

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=f"Analyze the following raw client request:\n\n{original_request}",
            config=types.GenerateContentConfig(
                system_instruction=_SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=LLMAnalysisDraft,
                temperature=0.2,
            ),
        )
    except genai_errors.APIError as exc:
        code = getattr(exc, "code", None)
        if code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Gemini API rate limit exceeded. Please wait and try again.",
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

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, LLMAnalysisDraft):
        return parsed

    raw_text = getattr(response, "text", None)
    if not raw_text:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API returned an empty response.",
        )

    try:
        return LLMAnalysisDraft.model_validate_json(raw_text)
    except (ValidationError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API returned invalid structured JSON.",
        ) from exc
