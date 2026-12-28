import re
from fastapi import HTTPException, status

from app.schemas import AnalyzeRequest

_TIMELINE_KEYWORDS = (
    "deadline",
    "timeline",
    "week",
    "weeks",
    "month",
    "months",
    "day",
    "days",
    "asap",
    "soon",
    "launch",
    "schedule",
    "quarter",
    "q1",
    "q2",
    "q3",
    "q4",
)

_BUDGET_KEYWORDS = (
    "budget",
    "cost",
    "price",
    "pricing",
    "rate",
    "fee",
    "usd",
    "eur",
    "gbp",
    "inr",
    "dollar",
    "dollars",
    "payment",
    "pay",
)


def validate_analyze_input(request: AnalyzeRequest) -> list[str]:
    """Validate consent and request bounds without mutating original_request."""
    if not request.ai_consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user consent is required before sending client text to Gemini AI.",
        )

    cleaned = request.original_request.strip()

    if len(cleaned) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Client request is too short to analyze. Please paste at least a short sentence (10+ characters).",
        )

    if len(cleaned) > 10000:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Client request exceeds the 10,000 character MVP limit.",
        )

    alpha_count = sum(1 for ch in cleaned if ch.isalpha())
    if alpha_count < 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Client request must contain meaningful text (at least 3 alphabetic characters).",
        )

    warnings: list[str] = []
    lowered = cleaned.lower()

    if len(cleaned.split()) < 12:
        warnings.append(
            "Very short request detected — most project details will be marked 'To be confirmed'."
        )

    has_timeline = any(
        re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in _TIMELINE_KEYWORDS
    )
    if not has_timeline:
        warnings.append("No timeline or deadline mentioned in the original request.")

    has_budget = any(
        re.search(rf"\b{re.escape(kw)}\b", lowered) for kw in _BUDGET_KEYWORDS
    ) or any(symbol in cleaned for symbol in ("$", "€", "£", "₹"))
    if not has_budget:
        warnings.append("No budget range mentioned in the original request.")

    return warnings
