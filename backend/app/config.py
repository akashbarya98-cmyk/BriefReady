import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

PLACEHOLDER_GEMINI_KEY = "your_gemini_api_key_here"


def parse_allowed_origins(raw: str) -> list[str]:
    """Parse comma-separated origins and strip whitespace and trailing slashes."""
    return [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip().rstrip("/")
    ]


GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

_raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
ALLOWED_ORIGINS: list[str] = parse_allowed_origins(_raw_origins)

ALLOWED_ORIGIN_REGEX: Optional[str] = (
    os.getenv("ALLOWED_ORIGIN_REGEX", "").strip() or None
)


def is_gemini_configured() -> bool:
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != PLACEHOLDER_GEMINI_KEY
