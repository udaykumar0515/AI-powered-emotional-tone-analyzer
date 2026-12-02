"""
main.py – FastAPI application entry point.

Registers all routers (auth, profile, sentiment, history, recommendation)
and provides /health readiness diagnostics.
Run with:
    uvicorn backend.main:app --port 8000
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import ACTIVE_DB_BACKEND, check_connection, init_db
from backend.routes import auth, profile, sentiment, history, recommendation
from backend.services.emotion import MODEL_DIR


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure database tables exist on startup (supports fresh SQLite/MySQL setups)."""
    init_db()
    yield


app = FastAPI(
    title="MoodMentor API",
    description=(
        "Backend for MoodMentor – AI-Powered Emotional Tone Analyzer & Wellness Platform.\n\n"
        "Features: User management, baseline VADER, DistilBERT emotion classification, "
        "uncertainty & safety guardrails, persistent history, and curated wellness recommendations."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Allow Streamlit (localhost) to call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(sentiment.router)
app.include_router(history.router)
app.include_router(recommendation.router)


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["meta"], summary="API health & readiness check")
def health() -> dict:
    """Return service, database, and emotion-model readiness."""
    return {
        "status": "ok",
        "service": "MoodMentor API",
        "version": "1.0.0",
        "database_backend": ACTIVE_DB_BACKEND,
        "database_connected": check_connection(),
        "model_ready": (MODEL_DIR / "config.json").exists(),
    }
