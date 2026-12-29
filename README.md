# BriefReady — Define the scope before you build.

> **Team SingleThread — Live Production Links**  
> **Live App:** https://briefready-2pg.pages.dev  
> **Live API Health:** https://briefready-dgg9.onrender.com/health  
> **Repository:** https://github.com/akashbarya98-cmyk/BriefReady

BriefReady is an AI-powered requirement clarification platform for freelance web developers. It turns vague, unstructured client messages into evidence-backed project briefs with strict provenance tracking, flagged ambiguous wording, explicit missing decisions, and prioritized clarification questions.

---

## Problem & Solution

**The Problem:** Freelance clients rarely send complete specifications. They send short, ambiguous messages like *"Build a modern business website with a contact form as soon as possible."* Standard AI tools often hallucinate unstated features, budgets, or timelines and present them as facts.

**The BriefReady Solution:**
- Preserves the **original client request verbatim** as an immutable source.
- Separates **Client Stated** facts (verified by deterministic substring matching) from **Ambiguous Wording**, **Missing Decisions ("To be confirmed")**, and **AI Suggestions**.
- Supports a **Client Answer Attestation Loop**: freelancers log client replies from Email/WhatsApp/Calls, attest them, and re-analyze to earn **Client Confirmed** status while preserving all manual edits.
- Provides **one-click copy** outputs for the Full Brief, Deliverables Checklist, and Client Questions.

---

## Core Provenance Rules

Every requirement and deliverable carries a strict provenance badge enforced by the Python backend:

| Provenance | Meaning | Authority Rule |
| :--- | :--- | :--- |
| **Client Stated** | Explicitly stated in the original client request | Must pass verbatim or normalized substring verification against `original_request`; otherwise auto-downgraded to `AI Suggestion`. |
| **Client Confirmed** | Confirmed by the client in follow-up replies | Earned only via `POST /update` when verified against a freelancer-attested `ClientAnswer`. |
| **Freelancer Proposed** | Added or adopted by the freelancer | Set only by user action in the UI; preserved untouched across AI re-analysis. |
| **AI Suggestion** | Recommended by Gemini, not client-approved | Default for AI recommendations and any downgraded unverified claims. |
| **To be confirmed** | Open decision or missing scope detail | Explicitly surfaced so nothing is silently assumed. |

---

## Tech Stack

- **Backend:** Python, FastAPI, Pydantic v2, `google-genai` (`gemini-2.5-flash`), `pytest`
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS v3, `lucide-react`
- **Persistence:** Local-first browser `localStorage` (no server database, no login required)

---

## Architecture Overview

```text
├── backend/
│   ├── app/
│   │   ├── config.py                  # Env loading, CORS normalization, Gemini key check
│   │   ├── schemas.py                 # Strict Pydantic v2 contracts
│   │   ├── main.py                    # FastAPI app, CORS, /health, /analyze, /update
│   │   └── services/
│   │       ├── input_validator.py     # Consent gate, bounds, non-blocking warnings
│   │       ├── gemini_client.py       # Structured JSON Gemini calls
│   │       ├── evidence_verifier.py   # Deterministic quote verification & provenance authority
│   │       ├── analyze_pipeline.py    # POST /analyze orchestration
│   │       └── update_pipeline.py     # POST /update attested re-analysis orchestration
│   └── tests/                         # Unit & endpoint test suite
├── frontend/
│   ├── public/                        # favicon.svg & Cloudflare Pages _redirects
│   └── src/
│       ├── types/brief.ts             # 1-to-1 TypeScript contracts & PROVENANCE_META
│       ├── lib/                       # api.ts, storage.ts, formatters.ts
│       ├── data/sampleRequests.ts     # One-click sample client requests
│       └── components/                # Header, RequestIntake, BriefWorkspace, etc.
└── render.yaml                        # Render Web Service blueprint
```

---

## Local Run Instructions

### 1. Backend (`backend/`)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env and add your GEMINI_API_KEY
uvicorn app.main:app --reload
```

Run backend tests:
```bash
cd backend
pytest -v
```

### 2. Frontend (`frontend/`)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Build for production:
```bash
cd frontend
npm run build
```

---

## Environment Variables

### Backend (`backend/.env`)
- `GEMINI_API_KEY`: Google Gemini API key from Google AI Studio.
- `GEMINI_MODEL`: Primary model ID (default: `gemini-3.5-flash`).
- `GEMINI_FALLBACK_MODELS`: Comma-separated fallback model IDs tried automatically on `429`/`404`/`503` errors (default: `gemini-3.5-flash-lite,gemini-2.5-flash-lite`).
- `ALLOWED_ORIGINS`: Comma-separated frontend URLs (e.g., `http://localhost:5173,https://your-app.pages.dev`). Trailing slashes are stripped automatically.
- `ALLOWED_ORIGIN_REGEX`: Optional regex for preview deployment URLs (e.g., `https://.*\.pages\.dev`).

### Frontend (`frontend/.env`)
- `VITE_API_BASE_URL`: Backend API base URL (default: `http://127.0.0.1:8000`).

---

## Deployment Guide

### Backend on Render (using `render.yaml`)
1. Connect this repository in Render as a Blueprint or Web Service with root directory `backend`.
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Health check path: `/health`
5. Set environment variables: `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash`, and `ALLOWED_ORIGINS` (your deployed frontend URL).

### Frontend on Cloudflare Pages
1. Connect this repository in Cloudflare Pages with root directory `frontend`.
2. Build command: `npm run build`
3. Build output directory: `dist`
4. Set environment variable: `VITE_API_BASE_URL` pointing to your Render backend URL.
5. SPA routing is handled automatically via `frontend/public/_redirects` (`frontend/vercel.json` is also included for Vercel).
