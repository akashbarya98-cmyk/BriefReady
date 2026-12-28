from fastapi import HTTPException, status

from app.schemas import UpdateBriefRequest, UpdateBriefResponse
from app.services.evidence_verifier import enforce_update_authority
from app.services.gemini_client import generate_update_draft


def run_update_pipeline(request: UpdateBriefRequest) -> UpdateBriefResponse:
    """Validate consent and attested answers, call Gemini, and enforce update authority."""
    if not request.ai_consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user consent is required before sending client text to Gemini AI.",
        )

    attested_answers = [
        ans
        for ans in request.current_brief.client_answers
        if ans.attested_by_freelancer and ans.answer_text.strip()
    ]
    if not attested_answers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Add and attest at least one client answer before re-analyzing the brief.",
        )

    draft = generate_update_draft(request.current_brief, attested_answers)
    updated_brief, changes_summary = enforce_update_authority(
        draft=draft,
        current_brief=request.current_brief,
        ai_consent_granted=request.ai_consent_granted,
    )
    return UpdateBriefResponse(brief=updated_brief, changes_summary=changes_summary)
