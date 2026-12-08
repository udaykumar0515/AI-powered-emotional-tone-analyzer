"""
main.py – FastAPI application entry point.

Registers all routers (auth, profile, sentiment, history, recommendation, admin),
tracks lightweight API latency/status metrics, and provides /health readiness diagnostics.
"""

from contextlib import asynccontextmanager
import threading
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.database import ACTIVE_DB_BACKEND, check_connection, init_db
from backend.routes import auth, profile, sentiment, history, recommendation, admin
from backend.services.emotion import MODEL_DIR

_START_TIME = time.time()
_METRICS_LOCK = threading.Lock()
_TOTAL_REQUESTS = 0
_ERROR_REQUESTS = 0
_ENDPOINT_STATS: dict[str, dict] = {}


def get_api_metrics_snapshot() -> dict:
    """Return thread-safe API request and latency metrics for the Admin Dashboard."""
    with _METRICS_LOCK:
        endpoints = [
            {
                "endpoint": key,
                "count": s["count"],
                "errors": s["errors"],
                "avg_ms": round(s["total_ms"] / s["count"], 2) if s["count"] else 0.0,
                "max_ms": round(s["max_ms"], 2),
                "last_status": s["last_status"],
            }
            for key, s in sorted(_ENDPOINT_STATS.items(), key=lambda x: x[1]["count"], reverse=True)
        ]
        err_rate = round((_ERROR_REQUESTS / _TOTAL_REQUESTS) * 100.0, 2) if _TOTAL_REQUESTS else 0.0
        return {
            "uptime_seconds": round(time.time() - _START_TIME, 1),
            "total_requests": _TOTAL_REQUESTS,
            "error_requests": _ERROR_REQUESTS,
            "error_rate_pct": err_rate,
            "endpoints": endpoints,
        }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure database tables and column migrations exist on startup."""
    init_db()
    yield


app = FastAPI(
    title="MoodMentor API",
    description=(
        "Backend for MoodMentor – AI-Powered Emotional Tone Analyzer & Wellness Platform.\n\n"
        "Features: User & admin management, baseline VADER, DistilBERT emotion classification, "
        "uncertainty & safety guardrails, persistent history, curated wellness recommendations, "
        "and platform-wide admin monitoring."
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


@app.middleware("http")
async def track_api_metrics(request: Request, call_next):
    """Record per-endpoint request counts, error rates, and latency."""
    global _TOTAL_REQUESTS, _ERROR_REQUESTS
    t0 = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        route = request.scope.get("route")
        route_path = getattr(route, "path", request.url.path)
        key = f"{request.method} {route_path}"
        is_err = status_code >= 400
        with _METRICS_LOCK:
            _TOTAL_REQUESTS += 1
            if is_err:
                _ERROR_REQUESTS += 1
            entry = _ENDPOINT_STATS.setdefault(
                key,
                {"count": 0, "errors": 0, "total_ms": 0.0, "max_ms": 0.0, "last_status": status_code},
            )
            entry["count"] += 1
            if is_err:
                entry["errors"] += 1
            entry["total_ms"] += elapsed_ms
            if elapsed_ms > entry["max_ms"]:
                entry["max_ms"] = elapsed_ms
            entry["last_status"] = status_code


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(sentiment.router)
app.include_router(history.router)
app.include_router(recommendation.router)
app.include_router(admin.router)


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
