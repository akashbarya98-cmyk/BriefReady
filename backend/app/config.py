import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

PLACEHOLDER_GEMINI_KEY = "your_gemini_api_key_here"
DEFAULT_FALLBACK_MODELS = "gemini-3.5-flash-lite,gemini-2.5-flash-lite"


def parse_allowed_origins(raw: str) -> list[str]:
    """Parse comma-separated origins and strip whitespace and trailing slashes."""
    return [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip().rstrip("/")
    ]


def parse_fallback_models(raw: str, primary_model: str) -> list[str]:
    """Parse comma-separated fallback models, deduplicated and excluding primary_model."""
    seen: set[str] = {primary_model}
    result: list[str] = []
    for item in raw.split(","):
        model = item.strip()
        if model and model not in seen:
            seen.add(model)
            result.append(model)
    return result


GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = (
    os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip() or "gemini-3.5-flash"
)
GEMINI_FALLBACK_MODELS: list[str] = parse_fallback_models(
    os.getenv("GEMINI_FALLBACK_MODELS", DEFAULT_FALLBACK_MODELS),
    GEMINI_MODEL,
)

_raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
ALLOWED_ORIGINS: list[str] = parse_allowed_origins(_raw_origins)

ALLOWED_ORIGIN_REGEX: Optional[str] = (
    os.getenv("ALLOWED_ORIGIN_REGEX", "").strip() or None
)


def get_model_chain() -> list[str]:
    """Return ordered primary + deduplicated fallback Gemini models."""
    chain: list[str] = [GEMINI_MODEL]
    for model in GEMINI_FALLBACK_MODELS:
        if model and model not in chain:
            chain.append(model)
    return chain


def is_gemini_configured() -> bool:
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != PLACEHOLDER_GEMINI_KEY
