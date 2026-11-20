"""
test_recommendation.py – Unit and integration tests for Milestone 3 recommendation engine & feedback.
"""

import pytest
from fastapi.testclient import TestClient
from backend.services.recommendation import (
    generate_recommendations,
    normalize_emotion,
    RECOMMENDATION_CATALOG,
)


# ── Service Unit Tests ────────────────────────────────────────────────────────

def test_normalize_emotion():
    assert normalize_emotion("joy") == "joy"
    assert normalize_emotion("love") == "joy"
    assert normalize_emotion("anxiety") == "fear"
    assert normalize_emotion("nervousness") == "fear"
    assert normalize_emotion("unknown_xyz") == "neutral"


@pytest.mark.parametrize("emotion", ["joy", "sadness", "anger", "fear", "surprise", "neutral"])
def test_generate_recommendations_all_canonical(emotion):
    recs = generate_recommendations(emotion, limit=3)
    assert len(recs) == 3
    for r in recs:
        assert "suggestion_id" in r
        assert "title" in r
        assert "category" in r
        assert "action_step" in r
        assert "description" in r


def test_generate_recommendations_with_secondary_emotion():
    # dominant joy, strong secondary fear
    emotions = {"joy": 0.65, "fear": 0.28, "sadness": 0.05}
    recs = generate_recommendations("joy", emotions=emotions, limit=3)
    assert len(recs) == 3
    categories = [r["category"] for r in recs]
    triggers = [r["emotion_trigger"] for r in recs]
    assert "fear" in triggers


# ── Integration API Tests ─────────────────────────────────────────────────────

def _register_and_login(client: TestClient, email: str = "pilot_user@example.com") -> str:
    client.post(
        "/auth/register",
        json={"name": "Pilot Tester", "email": email, "password": "password123"},
    )
    res = client.post(
        "/auth/login",
        json={"email": email, "password": "password123"},
    )
    return res.json()["access_token"]


def test_recommend_requires_auth(client: TestClient):
    res = client.post("/recommend", json={"dominant_emotion": "sadness"})
    assert res.status_code in (401, 403)


def test_recommend_endpoint_direct_emotion(client: TestClient):
    token = _register_and_login(client, "rec_direct@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post(
        "/recommend",
        json={"dominant_emotion": "sadness", "limit": 3},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["dominant_emotion"] == "sadness"
    assert len(data["recommendations"]) == 3
    first_item = data["recommendations"][0]
    assert first_item["status"] == "pending"
    assert first_item["id"] is not None


def test_recommend_with_analysis_id(client: TestClient):
    token = _register_and_login(client, "rec_history@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Analyze text first to create an analysis history record
    res_analysis = client.post(
        "/sentiment/analyze",
        json={"text": "I am so overwhelmed and afraid that this project deadline will fail."},
        headers=headers,
    )
    assert res_analysis.status_code == 200
    history_id = res_analysis.json()["results"][0]["saved_history_id"]
    assert history_id is not None

    # 2. Get recommendations for this analysis_id
    res_rec = client.post(
        "/recommend",
        json={"analysis_id": history_id, "limit": 3},
        headers=headers,
    )
    assert res_rec.status_code == 200
    data = res_rec.json()
    assert data["analysis_id"] == history_id
    assert len(data["recommendations"]) == 3

    # 3. Call again with same analysis_id -> returns existing persisted records
    res_rec_again = client.post(
        "/recommend",
        json={"analysis_id": history_id, "limit": 3},
        headers=headers,
    )
    assert res_rec_again.status_code == 200
    ids_1 = [r["id"] for r in data["recommendations"]]
    ids_2 = [r["id"] for r in res_rec_again.json()["recommendations"]]
    assert ids_1 == ids_2


def test_recommend_invalid_analysis_id(client: TestClient):
    token = _register_and_login(client, "rec_invalid@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post(
        "/recommend",
        json={"analysis_id": 999999},
        headers=headers,
    )
    assert res.status_code == 404


def test_feedback_submission_and_analytics(client: TestClient):
    token = _register_and_login(client, "feedback_flow@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Generate recommendations
    res_rec = client.post(
        "/recommend",
        json={"dominant_emotion": "anger", "limit": 4},
        headers=headers,
    )
    assert res_rec.status_code == 200
    recs = res_rec.json()["recommendations"]
    assert len(recs) == 3 or len(recs) == 4

    rec1_id = recs[0]["id"]
    rec2_id = recs[1]["id"]
    rec3_id = recs[2]["id"]

    # Accept rec 1 & 2 (2 accepted)
    r1 = client.post(
        f"/recommendations/{rec1_id}/feedback",
        json={"status": "accepted"},
        headers=headers,
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "accepted"

    r2 = client.post(
        f"/recommendations/{rec2_id}/feedback",
        json={"status": "accepted"},
        headers=headers,
    )
    assert r2.status_code == 200

    # Reject rec 3 (1 rejected)
    r3 = client.post(
        f"/recommendations/{rec3_id}/feedback",
        json={"status": "rejected"},
        headers=headers,
    )
    assert r3.status_code == 200
    assert r3.json()["status"] == "rejected"

    # Invalid status should return 422
    r_bad = client.post(
        f"/recommendations/{rec1_id}/feedback",
        json={"status": "maybe_later"},
        headers=headers,
    )
    assert r_bad.status_code == 422

    # Query analytics: 2 accepted out of 3 decided = 66.7% (target not met yet)
    res_analytics = client.get("/recommendations/analytics", headers=headers)
    assert res_analytics.status_code == 200
    adata = res_analytics.json()
    assert adata["accepted_count"] == 2
    assert adata["rejected_count"] == 1
    assert adata["total_decided"] == 3
    assert adata["acceptance_rate"] == 66.7
    assert adata["target_met"] is False

    # Now generate and accept two more to reach 4 accepted / 5 decided = 80.0% (target met!)
    res_rec2 = client.post(
        "/recommend",
        json={"dominant_emotion": "joy", "limit": 2},
        headers=headers,
    )
    for r in res_rec2.json()["recommendations"][:2]:
        client.post(
            f"/recommendations/{r['id']}/feedback",
            json={"status": "accepted"},
            headers=headers,
        )

    res_analytics2 = client.get("/recommendations/analytics", headers=headers)
    assert res_analytics2.status_code == 200
    adata2 = res_analytics2.json()
    assert adata2["accepted_count"] == 4
    assert adata2["rejected_count"] == 1
    assert adata2["total_decided"] == 5
    assert adata2["acceptance_rate"] == 80.0
    assert adata2["target_met"] is True

    # Verify GET /recommendations/habits returns the 4 accepted habits
    res_habits = client.get("/recommendations/habits", headers=headers)
    assert res_habits.status_code == 200
    hdata = res_habits.json()
    assert hdata["total"] == 4
    assert len(hdata["habits"]) == 4
    for h in hdata["habits"]:
        assert h["status"] == "accepted"
        assert "title" in h
        assert "action_step" in h
