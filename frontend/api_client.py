"""
api_client.py – Thin HTTP wrapper around the FastAPI backend.

All Streamlit pages call this module instead of making raw requests.
It reads BACKEND_URL from environment (defaults to localhost:8000).
Includes resilient error handling so connection drops or timeouts do not crash Streamlit.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
_TIMEOUT = 10  # seconds


def _headers(token: str | None = None) -> dict:
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _request(method: str, url: str, **kwargs) -> dict:
    """Execute HTTP request with unified error interception."""
    try:
        kwargs.setdefault("timeout", _TIMEOUT)
        r = requests.request(method, url, **kwargs)
        try:
            data = r.json()
        except Exception:
            data = {"detail": r.text}
        return {"status_code": r.status_code, "data": data}
    except requests.exceptions.Timeout:
        return {
            "status_code": 504,
            "error": "Request timed out. The backend server took too long to respond.",
            "data": {"detail": "Request timed out. Please verify backend server responsiveness."},
        }
    except requests.exceptions.ConnectionError:
        return {
            "status_code": 503,
            "error": "Could not connect to backend server. Please verify the backend is running on port 8000.",
            "data": {"detail": "Backend unreachable at " + BASE_URL},
        }
    except Exception as e:
        return {
            "status_code": 500,
            "error": str(e),
            "data": {"detail": str(e)},
        }


# ── Auth ──────────────────────────────────────────────────────────────────────

def register(name: str, email: str, password: str) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/auth/register",
        json={"name": name, "email": email, "password": password},
    )


def register_admin(name: str, email: str, password: str, admin_setup_key: str) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/auth/register-admin",
        json={
            "name": name,
            "email": email,
            "password": password,
            "admin_setup_key": admin_setup_key,
        },
    )


def login(email: str, password: str) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/auth/login",
        json={"email": email, "password": password},
    )


def get_me(token: str) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/auth/me",
        headers=_headers(token),
    )


# ── Profile ───────────────────────────────────────────────────────────────────

def get_profile(token: str) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/profile/",
        headers=_headers(token),
    )


def update_profile(
    token: str,
    name: str,
    age: int | None = None,
    gender: str | None = None,
    occupation: str | None = None,
    wellness_goal: str | None = None,
) -> dict:
    payload: dict = {
        "name": name,
        "age": age,
        "gender": gender,
        "occupation": occupation,
        "wellness_goal": wellness_goal,
    }
    return _request(
        "PUT",
        f"{BASE_URL}/profile/",
        json=payload,
        headers=_headers(token),
    )


def delete_account(token: str) -> dict:
    return _request(
        "DELETE",
        f"{BASE_URL}/profile/",
        headers=_headers(token),
    )


# ── Sentiment & Emotion ───────────────────────────────────────────────────────

def analyze_text(token: str, text: str) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/sentiment/analyze",
        json={"text": text},
        headers=_headers(token),
    )


def analyze_file(token: str, file_bytes: bytes, filename: str, csv_column: str = "") -> dict:
    auth_header = {"Authorization": f"Bearer {token}"}
    return _request(
        "POST",
        f"{BASE_URL}/sentiment/analyze-file",
        files={"file": (filename, file_bytes, "application/octet-stream")},
        data={"csv_column": csv_column},
        headers=auth_header,
    )


# ── Analysis History ──────────────────────────────────────────────────────────

def get_history(
    token: str,
    limit: int = 50,
    skip: int = 0,
    q: str = "",
    emotion: str = "",
    sentiment: str = "",
) -> dict:
    params: dict = {"limit": limit, "skip": skip}
    if q:
        params["q"] = q
    if emotion and emotion.lower() != "all":
        params["emotion"] = emotion.lower()
    if sentiment and sentiment.lower() != "all":
        params["sentiment"] = sentiment
    return _request(
        "GET",
        f"{BASE_URL}/history/",
        params=params,
        headers=_headers(token),
    )


def get_history_item(token: str, history_id: int) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/history/{history_id}",
        headers=_headers(token),
    )


def delete_history_item(token: str, history_id: int) -> dict:
    return _request(
        "DELETE",
        f"{BASE_URL}/history/{history_id}",
        headers=_headers(token),
    )


def clear_all_history(token: str) -> dict:
    return _request(
        "DELETE",
        f"{BASE_URL}/history/",
        headers=_headers(token),
    )


# ── Wellness Recommendations & Feedback ───────────────────────────────────────

def get_recommendations(
    token: str,
    analysis_id: int | None = None,
    dominant_emotion: str | None = None,
    emotions: dict | None = None,
    limit: int = 3,
) -> dict:
    body: dict = {"limit": limit}
    if analysis_id is not None:
        body["analysis_id"] = analysis_id
    if dominant_emotion is not None:
        body["dominant_emotion"] = dominant_emotion
    if emotions is not None:
        body["emotions"] = emotions

    return _request(
        "POST",
        f"{BASE_URL}/recommend",
        json=body,
        headers=_headers(token),
    )


def submit_recommendation_feedback(token: str, feedback_id: int, status: str) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/recommendations/{feedback_id}/feedback",
        json={"status": status},
        headers=_headers(token),
    )


def retry_recommendation(token: str, feedback_id: int) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/recommendations/{feedback_id}/retry",
        headers=_headers(token),
    )


def delete_recommendation(token: str, feedback_id: int) -> dict:
    return _request(
        "DELETE",
        f"{BASE_URL}/recommendations/{feedback_id}",
        headers=_headers(token),
    )


def get_recommendation_analytics(token: str) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/recommendations/analytics",
        headers=_headers(token),
    )


def get_user_habits(token: str) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/recommendations/habits",
        headers=_headers(token),
    )


def get_trend_insights(token: str) -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/recommendations/trend-insights",
        headers=_headers(token),
    )


# ── Admin Monitoring & Analytics ──────────────────────────────────────────────

def get_admin_overview(token: str, timeframe: str = "30d") -> dict:
    return _request(
        "GET",
        f"{BASE_URL}/admin/overview",
        params={"timeframe": timeframe},
        headers=_headers(token),
    )


def get_admin_model_metrics(token: str) -> dict:
    return _request("GET", f"{BASE_URL}/admin/model-metrics", headers=_headers(token))


def get_admin_rejected_recommendations(
    token: str, emotion: str = "", category: str = ""
) -> dict:
    params: dict = {}
    if emotion and emotion.lower() != "all":
        params["emotion"] = emotion.lower()
    if category and category.lower() != "all":
        params["category"] = category
    return _request(
        "GET",
        f"{BASE_URL}/admin/rejected-recommendations",
        params=params,
        headers=_headers(token),
    )


def get_admin_users(token: str) -> dict:
    return _request("GET", f"{BASE_URL}/admin/users", headers=_headers(token))


def get_admin_audit_trail(
    token: str, limit: int = 100, emotion: str = "", flagged_only: bool = False
) -> dict:
    params: dict = {"limit": limit, "flagged_only": flagged_only}
    if emotion and emotion.lower() != "all":
        params["emotion"] = emotion.lower()
    return _request(
        "GET",
        f"{BASE_URL}/admin/audit-trail",
        params=params,
        headers=_headers(token),
    )


def get_admin_api_metrics(token: str) -> dict:
    return _request("GET", f"{BASE_URL}/admin/api-metrics", headers=_headers(token))


def run_admin_benchmark(token: str, entries: int = 100) -> dict:
    return _request(
        "POST",
        f"{BASE_URL}/admin/benchmark",
        json={"entries": entries},
        headers=_headers(token),
        timeout=120,
    )


# ── Health ────────────────────────────────────────────────────────────────────

def health() -> bool:
    """Return True if the backend is reachable."""
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=3)
        return r.status_code == 200
    except requests.exceptions.RequestException:
        return False
