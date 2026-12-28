from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ProvenanceStatus(str, Enum):
    client_stated = "client_stated"
    client_confirmed = "client_confirmed"
    freelancer_proposed = "freelancer_proposed"
    ai_suggestion = "ai_suggestion"
    to_be_confirmed = "to_be_confirmed"


class RequirementCategory(str, Enum):
    functional = "functional"
    design = "design"
    content = "content"
    technical = "technical"
    timeline = "timeline"
    budget = "budget"
    constraint = "constraint"
    other = "other"


class EvidenceMatchType(str, Enum):
    verbatim = "verbatim"
    normalized = "normalized"
    attested_answer = "attested_answer"
    none = "none"


class PriorityLevel(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class RequirementStatus(str, Enum):
    confirmed = "confirmed"
    unclear = "unclear"
    missing = "missing"


class AmbiguityType(str, Enum):
    vague_expression = "vague_expression"
    ambiguous_requirement = "ambiguous_requirement"


class RequirementItem(BaseModel):
    id: str
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    status: RequirementStatus = RequirementStatus.confirmed
    evidence_quote: Optional[str] = None
    evidence_match_type: EvidenceMatchType = EvidenceMatchType.none
    attestation_note: Optional[str] = None
    source_answer_id: Optional[str] = None
    downgrade_reason: Optional[str] = None
    is_manually_edited: bool = False


class AmbiguousPhrase(BaseModel):
    id: str
    phrase: str
    ambiguity_type: AmbiguityType = AmbiguityType.vague_expression
    reason: str
    clarification_needed: str
    resolved: bool = False


class MissingDecision(BaseModel):
    id: str
    topic: str
    details: str
    impact: PriorityLevel
    provenance: Literal["to_be_confirmed", "client_confirmed", "freelancer_proposed"] = (
        "to_be_confirmed"
    )
    resolution_note: Optional[str] = None


class DeliverableItem(BaseModel):
    id: str
    title: str
    description: str
    provenance: ProvenanceStatus
    evidence_quote: Optional[str] = None
    included: bool = True
    is_manually_edited: bool = False


class ClarificationQuestion(BaseModel):
    id: str
    question: str
    why_it_matters: str
    priority: PriorityLevel
    priority_rank: int
    related_topic: str
    answered: bool = False


class ClientAnswer(BaseModel):
    id: str
    question_id: Optional[str] = None
    question_text: str
    answer_text: str
    attested_by_freelancer: bool
    source_channel: str
    attested_at: str


class BriefDocument(BaseModel):
    id: str
    created_at: str
    updated_at: str
    project_title: str
    project_summary: str
    original_request: str
    requirements: list[RequirementItem]
    ambiguous_phrases: list[AmbiguousPhrase]
    missing_decisions: list[MissingDecision]
    deliverables: list[DeliverableItem]
    questions: list[ClarificationQuestion]
    client_answers: list[ClientAnswer] = Field(default_factory=list)
    freelancer_notes: str = ""
    ai_consent_granted: bool


class AnalyzeRequest(BaseModel):
    original_request: str
    ai_consent_granted: bool


class AnalyzeResponse(BaseModel):
    brief: BriefDocument
    validation_warnings: list[str] = Field(default_factory=list)


class UpdateBriefRequest(BaseModel):
    current_brief: BriefDocument
    ai_consent_granted: bool


class UpdateBriefResponse(BaseModel):
    brief: BriefDocument
    changes_summary: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    gemini_configured: bool
    model: str
