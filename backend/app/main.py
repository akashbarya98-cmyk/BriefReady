from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import ALLOWED_ORIGINS, GEMINI_MODEL, is_gemini_configured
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
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
