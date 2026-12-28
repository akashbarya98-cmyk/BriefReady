from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import (
    ALLOWED_ORIGINS,
    ALLOWED_ORIGIN_REGEX,
    GEMINI_MODEL,
    is_gemini_configured,
)
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    UpdateBriefRequest,
    UpdateBriefResponse,
)
from app.services.analyze_pipeline import run_analyze_pipeline
from app.services.update_pipeline import run_update_pipeline

app = FastAPI(title="BriefReady API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


@app.get("/")
def get_root() -> dict[str, str]:
    return {
        "service": "BriefReady API",
        "status": "ok",
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="BriefReady API",
        gemini_configured=is_gemini_configured(),
        model=GEMINI_MODEL,
    )


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_request(payload: AnalyzeRequest) -> AnalyzeResponse:
    return run_analyze_pipeline(payload)


@app.post("/update", response_model=UpdateBriefResponse)
def update_brief(payload: UpdateBriefRequest) -> UpdateBriefResponse:
    return run_update_pipeline(payload)
