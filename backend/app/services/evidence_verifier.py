import re
from datetime import datetime, timezone
from typing import Literal, Optional, Protocol, Sequence
from uuid import uuid4

from app.schemas import (
    AmbiguityType,
    AmbiguousPhrase,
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
    ambiguity_type: AmbiguityType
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
    """Deterministically verify whether a quote exists in source_text.

    Note: Substring/normalized matching combined with deterministic polarity and
    hedging checks catches common meaning inversions, while nuanced semantic edge
    cases still require human review.
    """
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


_SOURCE_NEGATION_PATTERN = re.compile(
    r"\b(?:no need for|do not|no|not|without|don't|doesn't|never|exclude|excluding|avoid|except)\b",
    re.IGNORECASE,
)
_CLAIM_NEGATION_PATTERN = re.compile(
    r"\b(?:no need|no|without|not|exclude|excluding|disable|disabled|omit|none|never|avoid)\b",
    re.IGNORECASE,
)
_HEDGING_PATTERN = re.compile(
    r"\b(?:if budget allows|if time permits|maybe|possibly|might|optional|perhaps|later)\b",
    re.IGNORECASE,
)


def _find_quote_span(verified_quote: str, source_text: str) -> tuple[int, int]:
    idx = source_text.find(verified_quote)
    if idx != -1:
        return idx, idx + len(verified_quote)
    lower_idx = source_text.lower().find(verified_quote.lower())
    if lower_idx != -1:
        return lower_idx, lower_idx + len(verified_quote)
    return 0, 0


def check_quote_context(
    verified_quote: str,
    source_text: str,
    claim_text: str,
) -> tuple[bool, bool, Optional[str]]:
    """Inspect local prefix/suffix around a matched quote for polarity inversion or hedging.

    Returns (polarity_ok, is_hedged, reason).
    Deterministic polarity/hedging checks catch common meaning inversions, while
    complex semantic edge cases still require human review.
    """
    start, end = _find_quote_span(verified_quote, source_text)
    raw_prefix = source_text[max(0, start - 45) : start]
    prefix = re.split(r"[.!?;,]|\b(?:and|but)\b", raw_prefix, flags=re.IGNORECASE)[-1]
    raw_suffix = source_text[end : min(len(source_text), end + 30)]
    suffix = re.split(r"[.!?;,]|\b(?:and|but)\b", raw_suffix, flags=re.IGNORECASE)[0]

    source_prefix_negated = bool(_SOURCE_NEGATION_PATTERN.search(prefix))
    quote_itself_negated = bool(_SOURCE_NEGATION_PATTERN.search(verified_quote))
    source_negated = source_prefix_negated or quote_itself_negated
    claim_negated = bool(_CLAIM_NEGATION_PATTERN.search(claim_text))

    if source_negated and not claim_negated:
        return (
            False,
            False,
            "Context polarity mismatch: source text negates or excludes this phrase, "
            "so substring match was rejected.",
        )

    if not source_negated and claim_negated and not quote_itself_negated:
        return (
            False,
            False,
            "Context polarity mismatch: claim introduces a negation or exclusion not "
            "present in the source quote.",
        )

    is_hedged = bool(_HEDGING_PATTERN.search(prefix)) or bool(
        _HEDGING_PATTERN.search(suffix)
    )
    if is_hedged:
        return (
            True,
            True,
            "Source uses tentative/optional wording; kept as unclear pending confirmation.",
        )

    return True, False, None


def _resolve_verified_client_status(draft_status: Optional[RequirementStatus]) -> RequirementStatus:
    """Allow LLM to flag a verified client statement as unclear (e.g., contradictions)."""
    if draft_status == RequirementStatus.unclear:
        return RequirementStatus.unclear
    return RequirementStatus.confirmed


def _status_for_provenance(provenance: ProvenanceStatus) -> RequirementStatus:
    if provenance in (ProvenanceStatus.client_stated, ProvenanceStatus.client_confirmed):
        return RequirementStatus.confirmed
    if provenance == ProvenanceStatus.to_be_confirmed:
        return RequirementStatus.missing
    return RequirementStatus.unclear


def _is_focused_ambiguous_span(phrase: str, original_request: str) -> bool:
    """Reject lazy whole-sentence quotes when original_request has >= 8 words."""
    source_words = original_request.strip().split()
    if len(source_words) < 8:
        return True
    coverage = len(phrase.strip()) / max(len(original_request.strip()), 1)
    return coverage <= 0.85


_STOPWORDS = frozenset({
    "the", "a", "an", "is", "are", "was", "were", "be", "to", "of", "and", "or",
    "in", "on", "for", "with", "do", "you", "your", "what", "which", "how", "will",
    "can", "should", "would", "need", "needs", "have", "has", "this", "that",
})


def _deduplicate_questions(
    questions: Sequence[ClarificationQuestion],
) -> list[ClarificationQuestion]:
    """Remove near-duplicate questions using normalized text and token Jaccard overlap."""
    unique: list[ClarificationQuestion] = []
    seen_norms: set[str] = set()
    seen_token_sets: list[set[str]] = []

    for q in questions:
        norm = normalize_text(q.question)
        if not norm or norm in seen_norms:
            continue

        tokens = {t for t in norm.split() if t not in _STOPWORDS}
        is_duplicate = False
        if tokens:
            for existing_tokens in seen_token_sets:
                if not existing_tokens:
                    continue
                overlap = len(tokens & existing_tokens) / len(tokens | existing_tokens)
                if overlap >= 0.75:
                    is_duplicate = True
                    break

        if is_duplicate:
            continue

        seen_norms.add(norm)
        seen_token_sets.append(tokens)
        unique.append(q)

    return unique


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
                polarity_ok, is_hedged, context_reason = check_quote_context(
                    verified_quote,
                    original_request,
                    f"{req.title} {req.description}",
                )
                if polarity_ok:
                    resolved_status = (
                        RequirementStatus.unclear
                        if is_hedged
                        else _resolve_verified_client_status(getattr(req, "status", None))
                    )
                    verified_requirements.append(
                        RequirementItem(
                            id=req_id,
                            title=req.title,
                            description=req.description,
                            category=req.category,
                            provenance=ProvenanceStatus.client_stated,
                            status=resolved_status,
                            evidence_quote=verified_quote,
                            evidence_match_type=match_type,
                            downgrade_reason=context_reason if is_hedged else None,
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
                            status=RequirementStatus.unclear,
                            evidence_quote=None,
                            evidence_match_type=EvidenceMatchType.none,
                            downgrade_reason=context_reason,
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
                        status=RequirementStatus.unclear,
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
                    status=RequirementStatus.unclear,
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
                    status=_status_for_provenance(raw_prov),
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    downgrade_reason=None,
                )
            )

    verified_ambiguous: list[AmbiguousPhrase] = []
    for amb in draft.ambiguous_phrases:
        match_type, verified_quote = verify_quote_in_source(amb.phrase, original_request)
        if (
            match_type != EvidenceMatchType.none
            and verified_quote is not None
            and _is_focused_ambiguous_span(verified_quote, original_request)
        ):
            verified_ambiguous.append(
                AmbiguousPhrase(
                    id=f"amb-{len(verified_ambiguous) + 1}",
                    phrase=verified_quote,
                    ambiguity_type=getattr(
                        amb, "ambiguity_type", AmbiguityType.vague_expression
                    ),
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
                polarity_ok, _is_hedged, _reason = check_quote_context(
                    verified_quote,
                    original_request,
                    f"{deliv.title} {deliv.description}",
                )
                if polarity_ok:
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

    raw_questions = [
        ClarificationQuestion(
            id=f"q-{idx}",
            question=q.question,
            why_it_matters=q.why_it_matters,
            priority=q.priority,
            priority_rank=idx,
            related_topic=q.related_topic,
            answered=False,
        )
        for idx, q in enumerate(draft.questions, start=1)
    ]
    deduped_questions = _deduplicate_questions(raw_questions)
    sorted_questions = sorted(
        deduped_questions,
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
        for rank, q in enumerate(sorted_questions, start=1)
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


class UpdateRequirementDraftLike(Protocol):
    id: Optional[str]
    title: str
    description: str
    category: RequirementCategory
    provenance: ProvenanceStatus
    evidence_quote: Optional[str]
    source_answer_id: Optional[str]


class UpdateAmbiguousDraftLike(Protocol):
    id: Optional[str]
    phrase: str
    ambiguity_type: AmbiguityType
    reason: str
    clarification_needed: str
    resolved: bool


class UpdateDecisionDraftLike(Protocol):
    id: Optional[str]
    topic: str
    details: str
    impact: PriorityLevel
    provenance: Literal["to_be_confirmed", "client_confirmed", "freelancer_proposed"]
    source_answer_id: Optional[str]
    resolution_note: Optional[str]


class UpdateDeliverableDraftLike(Protocol):
    id: Optional[str]
    title: str
    description: str
    provenance: ProvenanceStatus
    evidence_quote: Optional[str]
    source_answer_id: Optional[str]


class UpdateQuestionDraftLike(Protocol):
    id: Optional[str]
    question: str
    why_it_matters: str
    priority: PriorityLevel
    related_topic: str
    answered: bool


class UpdateDraftLike(Protocol):
    project_title: str
    project_summary: str
    requirements: Sequence[UpdateRequirementDraftLike]
    ambiguous_phrases: Sequence[UpdateAmbiguousDraftLike]
    missing_decisions: Sequence[UpdateDecisionDraftLike]
    deliverables: Sequence[UpdateDeliverableDraftLike]
    questions: Sequence[UpdateQuestionDraftLike]


def _next_unique_id(prefix: str, candidate: Optional[str], used_ids: set[str]) -> str:
    if candidate and candidate not in used_ids:
        used_ids.add(candidate)
        return candidate
    idx = 1
    while f"{prefix}-{idx}" in used_ids:
        idx += 1
    new_id = f"{prefix}-{idx}"
    used_ids.add(new_id)
    return new_id


def enforce_update_authority(
    draft: UpdateDraftLike,
    current_brief: BriefDocument,
    ai_consent_granted: bool,
) -> tuple[BriefDocument, list[str]]:
    """Enforce attestation, immutability, manual-edit preservation, and provenance authority."""
    now_iso = datetime.now(timezone.utc).isoformat()
    original_request = current_brief.original_request

    attested_map: dict[str, ClientAnswer] = {
        ans.id: ans
        for ans in current_brief.client_answers
        if ans.attested_by_freelancer and ans.answer_text.strip()
    }
    answered_question_ids: set[str] = {
        ans.question_id
        for ans in current_brief.client_answers
        if ans.question_id and ans.answer_text.strip()
    }

    downgraded_count = 0

    # 1. Requirements: preserve manual edits, freelancer_proposed, and previously client_confirmed items
    preserved_reqs: list[RequirementItem] = [
        r
        for r in current_brief.requirements
        if r.is_manually_edited
        or r.provenance
        in (ProvenanceStatus.freelancer_proposed, ProvenanceStatus.client_confirmed)
    ]
    used_req_ids = {r.id for r in preserved_reqs}
    preserved_req_titles = {normalize_text(r.title) for r in preserved_reqs}

    updated_reqs: list[RequirementItem] = list(preserved_reqs)
    for req in draft.requirements:
        if (req.id and req.id in used_req_ids) or (
            normalize_text(req.title) in preserved_req_titles
        ):
            continue

        req_id = _next_unique_id("req", req.id, used_req_ids)
        raw_prov = ProvenanceStatus(req.provenance)

        if raw_prov == ProvenanceStatus.client_confirmed:
            ans = attested_map.get(req.source_answer_id) if req.source_answer_id else None
            if ans is not None:
                match_type, verified_quote = verify_quote_in_source(
                    req.evidence_quote, ans.answer_text
                )
                if match_type != EvidenceMatchType.none and verified_quote is not None:
                    polarity_ok, is_hedged, context_reason = check_quote_context(
                        verified_quote,
                        ans.answer_text,
                        f"{req.title} {req.description}",
                    )
                    if polarity_ok:
                        resolved_status = (
                            RequirementStatus.unclear
                            if is_hedged
                            else _resolve_verified_client_status(
                                getattr(req, "status", None)
                            )
                        )
                        updated_reqs.append(
                            RequirementItem(
                                id=req_id,
                                title=req.title,
                                description=req.description,
                                category=req.category,
                                provenance=ProvenanceStatus.client_confirmed,
                                status=resolved_status,
                                evidence_quote=verified_quote,
                                evidence_match_type=EvidenceMatchType.attested_answer,
                                attestation_note=(
                                    f"Attested by freelancer ({ans.source_channel}, "
                                    f"{ans.attested_at[:10]})"
                                ),
                                source_answer_id=ans.id,
                                downgrade_reason=context_reason if is_hedged else None,
                            )
                        )
                        continue
                    downgraded_count += 1
                    updated_reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=req.title,
                            description=req.description,
                            category=req.category,
                            provenance=ProvenanceStatus.ai_suggestion,
                            status=RequirementStatus.unclear,
                            evidence_quote=None,
                            evidence_match_type=EvidenceMatchType.none,
                            attestation_note=None,
                            source_answer_id=None,
                            downgrade_reason=context_reason,
                        )
                    )
                    continue

            downgraded_count += 1
            updated_reqs.append(
                RequirementItem(
                    id=req_id,
                    title=req.title,
                    description=req.description,
                    category=req.category,
                    provenance=ProvenanceStatus.ai_suggestion,
                    status=RequirementStatus.unclear,
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    attestation_note=None,
                    source_answer_id=None,
                    downgrade_reason=(
                        "Downgraded from client_confirmed: missing attested source_answer_id "
                        "or quote not found in attested answer."
                    ),
                )
            )
        elif raw_prov == ProvenanceStatus.client_stated:
            match_type, verified_quote = verify_quote_in_source(
                req.evidence_quote, original_request
            )
            if match_type != EvidenceMatchType.none and verified_quote is not None:
                polarity_ok, is_hedged, context_reason = check_quote_context(
                    verified_quote,
                    original_request,
                    f"{req.title} {req.description}",
                )
                if polarity_ok:
                    resolved_status = (
                        RequirementStatus.unclear
                        if is_hedged
                        else _resolve_verified_client_status(getattr(req, "status", None))
                    )
                    updated_reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=req.title,
                            description=req.description,
                            category=req.category,
                            provenance=ProvenanceStatus.client_stated,
                            status=resolved_status,
                            evidence_quote=verified_quote,
                            evidence_match_type=match_type,
                            downgrade_reason=context_reason if is_hedged else None,
                        )
                    )
                else:
                    downgraded_count += 1
                    updated_reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=req.title,
                            description=req.description,
                            category=req.category,
                            provenance=ProvenanceStatus.ai_suggestion,
                            status=RequirementStatus.unclear,
                            evidence_quote=None,
                            evidence_match_type=EvidenceMatchType.none,
                            downgrade_reason=context_reason,
                        )
                    )
            else:
                downgraded_count += 1
                updated_reqs.append(
                    RequirementItem(
                        id=req_id,
                        title=req.title,
                        description=req.description,
                        category=req.category,
                        provenance=ProvenanceStatus.ai_suggestion,
                        status=RequirementStatus.unclear,
                        evidence_quote=None,
                        evidence_match_type=EvidenceMatchType.none,
                        downgrade_reason=(
                            "Downgraded from client_stated: claimed evidence quote was "
                            "missing or could not be verified in the original request."
                        ),
                    )
                )
        elif raw_prov == ProvenanceStatus.freelancer_proposed:
            downgraded_count += 1
            updated_reqs.append(
                RequirementItem(
                    id=req_id,
                    title=req.title,
                    description=req.description,
                    category=req.category,
                    provenance=ProvenanceStatus.ai_suggestion,
                    status=RequirementStatus.unclear,
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    downgrade_reason=(
                        "Downgraded from freelancer_proposed: AI cannot assign "
                        "freelancer_proposed."
                    ),
                )
            )
        else:
            updated_reqs.append(
                RequirementItem(
                    id=req_id,
                    title=req.title,
                    description=req.description,
                    category=req.category,
                    provenance=raw_prov,
                    status=_status_for_provenance(raw_prov),
                    evidence_quote=None,
                    evidence_match_type=EvidenceMatchType.none,
                    downgrade_reason=None,
                )
            )

    # 2. Ambiguous phrases: preserve verified existing phrases and allow resolved=True
    draft_amb_resolved_by_norm = {
        normalize_text(a.phrase): a.resolved for a in draft.ambiguous_phrases
    }
    updated_ambiguous: list[AmbiguousPhrase] = []
    used_amb_ids: set[str] = set()
    seen_amb_norms: set[str] = set()

    for existing_amb in current_brief.ambiguous_phrases:
        match_type, verified_quote = verify_quote_in_source(
            existing_amb.phrase, original_request
        )
        if match_type != EvidenceMatchType.none and verified_quote is not None:
            norm_phrase = normalize_text(verified_quote)
            seen_amb_norms.add(norm_phrase)
            used_amb_ids.add(existing_amb.id)
            is_resolved = existing_amb.resolved or (
                bool(attested_map) and draft_amb_resolved_by_norm.get(norm_phrase, False)
            )
            updated_ambiguous.append(
                AmbiguousPhrase(
                    id=existing_amb.id,
                    phrase=verified_quote,
                    ambiguity_type=existing_amb.ambiguity_type,
                    reason=existing_amb.reason,
                    clarification_needed=existing_amb.clarification_needed,
                    resolved=is_resolved,
                )
            )

    for amb in draft.ambiguous_phrases:
        match_type, verified_quote = verify_quote_in_source(amb.phrase, original_request)
        if (
            match_type != EvidenceMatchType.none
            and verified_quote is not None
            and _is_focused_ambiguous_span(verified_quote, original_request)
        ):
            norm_phrase = normalize_text(verified_quote)
            if norm_phrase in seen_amb_norms:
                continue
            seen_amb_norms.add(norm_phrase)
            amb_id = _next_unique_id("amb", amb.id, used_amb_ids)
            updated_ambiguous.append(
                AmbiguousPhrase(
                    id=amb_id,
                    phrase=verified_quote,
                    ambiguity_type=getattr(
                        amb, "ambiguity_type", AmbiguityType.vague_expression
                    ),
                    reason=amb.reason,
                    clarification_needed=amb.clarification_needed,
                    resolved=bool(attested_map) and amb.resolved,
                )
            )

    # 3. Missing decisions: preserve freelancer_proposed and client_confirmed
    preserved_decs: list[MissingDecision] = [
        d
        for d in current_brief.missing_decisions
        if d.provenance in ("freelancer_proposed", "client_confirmed")
    ]
    used_dec_ids = {d.id for d in preserved_decs}
    preserved_dec_topics = {normalize_text(d.topic) for d in preserved_decs}

    updated_decisions: list[MissingDecision] = list(preserved_decs)
    for dec in draft.missing_decisions:
        if (dec.id and dec.id in used_dec_ids) or (
            normalize_text(dec.topic) in preserved_dec_topics
        ):
            continue
        dec_id = _next_unique_id("dec", dec.id, used_dec_ids)
        if (
            dec.provenance == "client_confirmed"
            and dec.source_answer_id in attested_map
            and dec.resolution_note
            and dec.resolution_note.strip()
        ):
            updated_decisions.append(
                MissingDecision(
                    id=dec_id,
                    topic=dec.topic,
                    details=dec.details,
                    impact=dec.impact,
                    provenance="client_confirmed",
                    resolution_note=dec.resolution_note.strip(),
                )
            )
        else:
            updated_decisions.append(
                MissingDecision(
                    id=dec_id,
                    topic=dec.topic,
                    details=dec.details,
                    impact=dec.impact,
                    provenance="to_be_confirmed",
                    resolution_note=None,
                )
            )

    # 4. Deliverables: preserve manual edits, freelancer_proposed, and client_confirmed items
    preserved_delivs: list[DeliverableItem] = [
        d
        for d in current_brief.deliverables
        if d.is_manually_edited
        or d.provenance
        in (ProvenanceStatus.freelancer_proposed, ProvenanceStatus.client_confirmed)
    ]
    used_del_ids = {d.id for d in preserved_delivs}
    preserved_del_titles = {normalize_text(d.title) for d in preserved_delivs}

    updated_deliverables: list[DeliverableItem] = list(preserved_delivs)
    for deliv in draft.deliverables:
        if (deliv.id and deliv.id in used_del_ids) or (
            normalize_text(deliv.title) in preserved_del_titles
        ):
            continue

        del_id = _next_unique_id("del", deliv.id, used_del_ids)
        raw_prov = ProvenanceStatus(deliv.provenance)

        if raw_prov == ProvenanceStatus.client_confirmed:
            ans = (
                attested_map.get(deliv.source_answer_id)
                if deliv.source_answer_id
                else None
            )
            if ans is not None:
                match_type, verified_quote = verify_quote_in_source(
                    deliv.evidence_quote, ans.answer_text
                )
                if match_type != EvidenceMatchType.none and verified_quote is not None:
                    polarity_ok, _is_hedged, _reason = check_quote_context(
                        verified_quote,
                        ans.answer_text,
                        f"{deliv.title} {deliv.description}",
                    )
                    if polarity_ok:
                        updated_deliverables.append(
                            DeliverableItem(
                                id=del_id,
                                title=deliv.title,
                                description=deliv.description,
                                provenance=ProvenanceStatus.client_confirmed,
                                evidence_quote=verified_quote,
                                included=True,
                                is_manually_edited=False,
                            )
                        )
                        continue
            downgraded_count += 1
        elif raw_prov == ProvenanceStatus.client_stated:
            match_type, verified_quote = verify_quote_in_source(
                deliv.evidence_quote, original_request
            )
            if match_type != EvidenceMatchType.none and verified_quote is not None:
                polarity_ok, _is_hedged, _reason = check_quote_context(
                    verified_quote,
                    original_request,
                    f"{deliv.title} {deliv.description}",
                )
                if polarity_ok:
                    updated_deliverables.append(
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
            downgraded_count += 1
        elif raw_prov == ProvenanceStatus.freelancer_proposed:
            downgraded_count += 1

        updated_deliverables.append(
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

    # 5. Questions: retain existing, mark answered, add new follow-ups, sort unanswered first
    combined_questions: list[ClarificationQuestion] = []
    used_q_ids: set[str] = set()
    seen_q_norms: set[str] = set()

    for q in current_brief.questions:
        used_q_ids.add(q.id)
        seen_q_norms.add(normalize_text(q.question))
        is_answered = q.answered or (q.id in answered_question_ids)
        combined_questions.append(
            ClarificationQuestion(
                id=q.id,
                question=q.question,
                why_it_matters=q.why_it_matters,
                priority=q.priority,
                priority_rank=q.priority_rank,
                related_topic=q.related_topic,
                answered=is_answered,
            )
        )

    for q_draft in draft.questions:
        norm_q = normalize_text(q_draft.question)
        if (q_draft.id and q_draft.id in used_q_ids) or (norm_q in seen_q_norms):
            continue
        seen_q_norms.add(norm_q)
        q_id = _next_unique_id("q", q_draft.id, used_q_ids)
        combined_questions.append(
            ClarificationQuestion(
                id=q_id,
                question=q_draft.question,
                why_it_matters=q_draft.why_it_matters,
                priority=q_draft.priority,
                priority_rank=0,
                related_topic=q_draft.related_topic,
                answered=q_id in answered_question_ids,
            )
        )

    deduped_questions = _deduplicate_questions(combined_questions)
    sorted_questions = sorted(
        deduped_questions,
        key=lambda q: (1 if q.answered else 0, _PRIORITY_ORDER.get(q.priority, 99)),
    )
    ranked_questions = [
        ClarificationQuestion(
            id=q.id,
            question=q.question,
            why_it_matters=q.why_it_matters,
            priority=q.priority,
            priority_rank=rank,
            related_topic=q.related_topic,
            answered=q.answered,
        )
        for rank, q in enumerate(sorted_questions, start=1)
    ]

    updated_brief = BriefDocument(
        id=current_brief.id,
        created_at=current_brief.created_at,
        updated_at=now_iso,
        project_title=draft.project_title,
        project_summary=draft.project_summary,
        original_request=current_brief.original_request,
        requirements=updated_reqs,
        ambiguous_phrases=updated_ambiguous,
        missing_decisions=updated_decisions,
        deliverables=updated_deliverables,
        questions=ranked_questions,
        client_answers=current_brief.client_answers,
        freelancer_notes=current_brief.freelancer_notes,
        ai_consent_granted=ai_consent_granted,
    )

    prev_confirmed_reqs = sum(
        1 for r in current_brief.requirements if r.provenance == ProvenanceStatus.client_confirmed
    )
    new_confirmed_reqs = sum(
        1 for r in updated_reqs if r.provenance == ProvenanceStatus.client_confirmed
    )
    newly_confirmed = max(0, new_confirmed_reqs - prev_confirmed_reqs)
    resolved_decisions = sum(
        1 for d in updated_decisions if d.provenance != "to_be_confirmed"
    )
    open_decisions = sum(
        1 for d in updated_decisions if d.provenance == "to_be_confirmed"
    )
    resolved_ambiguous = sum(1 for a in updated_ambiguous if a.resolved)
    preserved_total = len(preserved_reqs) + len(preserved_delivs) + len(preserved_decs)

    changes_summary: list[str] = [
        f"{newly_confirmed} requirement(s) newly confirmed via attested answers ({new_confirmed_reqs} total confirmed).",
        f"Missing decisions: {resolved_decisions} resolved, {open_decisions} still To be confirmed.",
        f"Ambiguous phrases resolved: {resolved_ambiguous} of {len(updated_ambiguous)}.",
    ]
    if preserved_total > 0:
        changes_summary.append(
            f"{preserved_total} manually edited or freelancer-proposed item(s) preserved untouched."
        )
    if downgraded_count > 0:
        changes_summary.append(
            f"{downgraded_count} unsupported AI claim(s) downgraded to AI Suggestion."
        )

    return updated_brief, changes_summary
