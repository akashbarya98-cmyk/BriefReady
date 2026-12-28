import re
from datetime import datetime, timezone
from typing import Protocol, Sequence
from uuid import uuid4

from app.schemas import (
    AmbiguousPhrase,
    BriefDocument,
    DeliverableItem,
    EvidenceMatchType,
    MissingDecision,
    PriorityLevel,
    ProvenanceStatus,
    RequirementCategory,
    RequirementItem,
    ClarificationQuestion,
)

_PRIORITY_ORDER: dict[PriorityLevel, int] = {
    PriorityLevel.high: 0,
    PriorityLevel.medium: 1,
    PriorityLevel.low: 2,
}


class RequirementDraftLike(Protocol):
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    evidence_quote: str | None


class AmbiguousPhraseDraftLike(Protocol):
    phrase: str
    reason: str
    clarification_needed: str


class MissingDecisionDraftLike(Protocol):
    topic: str
    details: str
    impact: PriorityLevel


class DeliverableDraftLike(Protocol):
    title: str
    description: str
    provenance: ProvenanceStatus
    evidence_quote: str | None


class QuestionDraftLike(Protocol):
    question: str
    why_it_matters: str
    priority: PriorityLevel
    related_topic: str


class AnalysisDraftLike(Protocol):
    project_title: str
    project_summary: str
    requirements: Sequence[RequirementDraftLike]
    ambiguous_phrases: Sequence[AmbiguousPhraseDraftLike]
    missing_decisions: Sequence[MissingDecisionDraftLike]
    deliverables: Sequence[DeliverableDraftLike]
    questions: Sequence[QuestionDraftLike]


def normalize_text(text: str) -> str:
    """Normalize smart punctuation, casing, and whitespace for resilient matching."""
    replaced = (
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2212", "-")
        .lower()
    )
    alnum_only = re.sub(r"[^a-z0-9]+", " ", replaced)
    return re.sub(r"\s+", " ", alnum_only).strip()


def verify_quote_in_source(
    quote: str | None, source_text: str
) -> tuple[EvidenceMatchType, str | None]:
    """Deterministically verify whether a quote exists in source_text."""
    if quote is None or len(quote.strip()) < 2:
        return EvidenceMatchType.none, None

    if quote in source_text:
        return EvidenceMatchType.verbatim, quote

    stripped = quote.strip()
    if stripped in source_text:
        return EvidenceMatchType.verbatim, stripped

    lower_source = source_text.lower()
    idx = lower_source.find(quote.lower())
    if idx != -1:
        return EvidenceMatchType.verbatim, source_text[idx : idx + len(quote)]

    idx_stripped = lower_source.find(stripped.lower())
    if idx_stripped != -1:
        return EvidenceMatchType.verbatim, source_text[idx_stripped : idx_stripped + len(stripped)]

    norm_quote = normalize_text(stripped)
    if len(norm_quote) >= 2 and norm_quote in normalize_text(source_text):
        return EvidenceMatchType.normalized, stripped

    return EvidenceMatchType.none, None


def enforce_analysis_authority(
    draft: AnalysisDraftLike,
    original_request: str,
    ai_consent_granted: bool,
) -> BriefDocument:
    """Enforce provenance, evidence, and ordering invariants on an LLM draft."""
    now_iso = datetime.now(timezone.utc).isoformat()

    verified_requirements: list[RequirementItem] = []
    for idx, req in enumerate(draft.requirements, start=1):
        req_id = f"req-{idx}"
        raw_prov = ProvenanceStatus(req.provenance)

        if raw_prov == ProvenanceStatus.client_stated:
            match_type, verified_quote = verify_quote_in_source(
                req.evidence_quote, original_request
            )
            if match_type != EvidenceMatchType.none and verified_quote is not None:
                verified_requirements.append(
                    RequirementItem(
                        id=req_id,
                        title=req.title,
                        description=req.description,
                        category=req.category,
                        provenance=ProvenanceStatus.client_stated,
                        evidence_quote=verified_quote,
                        evidence_match_type=match_type,
                        downgrade_reason=None,
                    )
                )
            else:
                verified_requirements.append(
                    RequirementItem(
                        id=req_id,
                        title=req.title,
                        description=req.description,
                        category=req.category,
                        provenance=ProvenanceStatus.ai_suggestion,
                        evidence_quote=None,
                        evidence_match_type=EvidenceMatchType.none,
                        downgrade_reason=(
                            "Downgraded from client_stated: claimed evidence quote was "
                            "missing or could not be verified in the original request."
                        ),
                    )
                )
        elif raw_prov in (
            ProvenanceStatus.client_confirmed,
            ProvenanceStatus.freelancer_proposed,
        ):
            verified_requirements.append(
                RequirementItem(
                    id=req_id,
                    title=req.title,
                    description=req.description,
                    category=req.category,
                    provenance=ProvenanceStatus.ai_suggestion,
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    downgrade_reason=(
                        f"Downgraded from {raw_prov.value}: initial analysis cannot "
                        "assign client_confirmed or freelancer_proposed."
                    ),
                )
            )
        else:
            verified_requirements.append(
                RequirementItem(
                    id=req_id,
                    title=req.title,
                    description=req.description,
                    category=req.category,
                    provenance=raw_prov,
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    downgrade_reason=None,
                )
            )

    verified_ambiguous: list[AmbiguousPhrase] = []
    for amb in draft.ambiguous_phrases:
        match_type, verified_quote = verify_quote_in_source(amb.phrase, original_request)
        if match_type != EvidenceMatchType.none and verified_quote is not None:
            verified_ambiguous.append(
                AmbiguousPhrase(
                    id=f"amb-{len(verified_ambiguous) + 1}",
                    phrase=verified_quote,
                    reason=amb.reason,
                    clarification_needed=amb.clarification_needed,
                    resolved=False,
                )
            )

    verified_decisions: list[MissingDecision] = [
        MissingDecision(
            id=f"dec-{idx}",
            topic=dec.topic,
            details=dec.details,
            impact=dec.impact,
            provenance="to_be_confirmed",
            resolution_note=None,
        )
        for idx, dec in enumerate(draft.missing_decisions, start=1)
    ]

    verified_deliverables: list[DeliverableItem] = []
    for idx, deliv in enumerate(draft.deliverables, start=1):
        del_id = f"del-{idx}"
        raw_prov = ProvenanceStatus(deliv.provenance)
        if raw_prov == ProvenanceStatus.client_stated:
            match_type, verified_quote = verify_quote_in_source(
                deliv.evidence_quote, original_request
            )
            if match_type != EvidenceMatchType.none and verified_quote is not None:
                verified_deliverables.append(
                    DeliverableItem(
                        id=del_id,
                        title=deliv.title,
                        description=deliv.description,
                        provenance=ProvenanceStatus.client_stated,
                        evidence_quote=verified_quote,
                        included=True,
                        is_manually_edited=False,
                    )
                )
                continue

        verified_deliverables.append(
            DeliverableItem(
                id=del_id,
                title=deliv.title,
                description=deliv.description,
                provenance=ProvenanceStatus.ai_suggestion,
                evidence_quote=None,
                included=True,
                is_manually_edited=False,
            )
        )

    sorted_questions_draft = sorted(
        draft.questions,
        key=lambda q: _PRIORITY_ORDER.get(PriorityLevel(q.priority), 99),
    )
    verified_questions: list[ClarificationQuestion] = [
        ClarificationQuestion(
            id=f"q-{rank}",
            question=q.question,
            why_it_matters=q.why_it_matters,
            priority=q.priority,
            priority_rank=rank,
            related_topic=q.related_topic,
            answered=False,
        )
        for rank, q in enumerate(sorted_questions_draft, start=1)
    ]

    return BriefDocument(
        id=str(uuid4()),
        created_at=now_iso,
        updated_at=now_iso,
        project_title=draft.project_title,
        project_summary=draft.project_summary,
        original_request=original_request,
        requirements=verified_requirements,
        ambiguous_phrases=verified_ambiguous,
        missing_decisions=verified_decisions,
        deliverables=verified_deliverables,
        questions=verified_questions,
        client_answers=[],
        freelancer_notes="",
        ai_consent_granted=ai_consent_granted,
    )
