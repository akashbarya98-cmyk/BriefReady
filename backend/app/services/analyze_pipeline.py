from app.schemas import AnalyzeRequest, AnalyzeResponse
from app.services.evidence_verifier import enforce_analysis_authority
from app.services.gemini_client import generate_analysis_draft
from app.services.input_validator import validate_analyze_input


def run_analyze_pipeline(request: AnalyzeRequest) -> AnalyzeResponse:
    """Validate input, call Gemini for a draft, and enforce backend authority."""
    warnings = validate_analyze_input(request)
    draft = generate_analysis_draft(request.original_request)
    brief = enforce_analysis_authority(
        draft=draft,
        original_request=request.original_request,
        ai_consent_granted=request.ai_consent_granted,
    )
    return AnalyzeResponse(brief=brief, validation_warnings=warnings)
