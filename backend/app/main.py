from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import ALLOWED_ORIGINS, GEMINI_MODEL, is_gemini_configured
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    UpdateBriefRequest,
    UpdateBriefResponse,
)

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
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@app.post("/update", response_model=UpdateBriefResponse)
def update_brief(payload: UpdateBriefRequest) -> UpdateBriefResponse:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )
