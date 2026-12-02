"""
test_e2e.py – End-to-end audit-trail, edge-case, export, guardrail, and CLI tests.
"""

import io
import json
from pathlib import Path
from fastapi.testclient import TestClient

from backend.services.emotion import get_emotion_classifier
from frontend.export_utils import build_history_csv, build_summary_pdf, format_emotion_display
from moodmentor.cli import main as cli_main


def _auth_headers(client: TestClient, email: str = "e2e_user@example.com") -> dict[str, str]:
    client.post(
        "/auth/register",
        json={"name": "E2E Tester", "email": email, "password": "password123"},
    )
    res = client.post(
        "/auth/login",
        json={"email": email, "password": "password123"},
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_readiness_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "database_backend" in data
    assert "model_ready" in data


def test_full_e2e_audit_trail_pipeline(client: TestClient):
    """
    Trace one complete user journey from authentication through emotion analysis,
    recommendations, retry, feedback, habits, trend insights, search/filters,
    export formatting, bulk deletion, and account deletion.
    """
    headers = _auth_headers(client, "audit_trail@example.com")

    # 1. Analyze multiple reflections (stress + joy + calm)
    stress_1 = client.post(
        "/sentiment/analyze",
        json={"text": "I feel overwhelmed and worried about missing tomorrow's deadline."},
        headers=headers,
    )
    assert stress_1.status_code == 200
    r1 = stress_1.json()["results"][0]
    assert r1["saved_history_id"] is not None
    assert "top_confidence" in r1
    assert "uncertainty_flag" in r1
    h1_id = r1["saved_history_id"]

    stress_2 = client.post(
        "/sentiment/analyze",
        json={"text": "Still terrified and stressed about the upcoming audit meeting."},
        headers=headers,
    )
    assert stress_2.status_code == 200

    joy_res = client.post(
        "/sentiment/analyze",
        json={"text": "I am thrilled and grateful for our amazing team launch!"},
        headers=headers,
    )
    assert joy_res.status_code == 200
    h_joy_id = joy_res.json()["results"][0]["saved_history_id"]

    # 2. Generate recommendations linked to h1_id
    rec_resp = client.post("/recommend", json={"analysis_id": h1_id, "limit": 3}, headers=headers)
    assert rec_resp.status_code == 200
    recs = rec_resp.json()["recommendations"]
    assert len(recs) == 3

    # 3. Retry one recommendation ("Try another suggestion")
    orig_sug_id = recs[0]["suggestion_id"]
    retry_resp = client.post(f"/recommendations/{recs[0]['id']}/retry", headers=headers)
    assert retry_resp.status_code == 200
    new_rec = retry_resp.json()
    assert new_rec["suggestion_id"] != orig_sug_id
    assert new_rec["status"] == "pending"

    # 4. Accept 4 recommendations across analyses & reject 1 -> 80.0% (>= 80% target)
    for r in recs:
        fb = client.post(
            f"/recommendations/{r['id']}/feedback",
            json={"status": "accepted"},
            headers=headers,
        )
        assert fb.status_code == 200

    rec_joy = client.post("/recommend", json={"analysis_id": h_joy_id, "limit": 2}, headers=headers).json()["recommendations"]
    assert client.post(f"/recommendations/{rec_joy[0]['id']}/feedback", json={"status": "accepted"}, headers=headers).status_code == 200
    assert client.post(f"/recommendations/{rec_joy[1]['id']}/feedback", json={"status": "rejected"}, headers=headers).status_code == 200

    analytics = client.get("/recommendations/analytics", headers=headers).json()
    assert analytics["acceptance_rate"] == 80.0
    assert analytics["target_threshold"] == 80.0
    assert analytics["target_met"] is True

    # 5. Habits retrieval and deletion
    habits = client.get("/recommendations/habits", headers=headers).json()["habits"]
    assert len(habits) == 4
    del_habit = client.delete(f"/recommendations/{habits[0]['id']}", headers=headers)
    assert del_habit.status_code == 200
    assert len(client.get("/recommendations/habits", headers=headers).json()["habits"]) == 3

    # 6. Trend-linked insights should detect repeated stress/fear pattern
    trends = client.get("/recommendations/trend-insights", headers=headers).json()
    assert trends["trend_detected"] is True
    assert len(trends["suggestions"]) >= 1

    # 7. Search & Filters in /history/
    q_res = client.get("/history/?q=deadline", headers=headers).json()
    assert q_res["total"] == 1
    assert "deadline" in q_res["items"][0]["original_text"].lower()

    pol_res = client.get("/history/?sentiment=Positive", headers=headers).json()
    assert pol_res["total"] >= 1
    assert all(it["sentiment_label"] == "Positive" for it in pol_res["items"])

    # 8. Clear all history & delete account
    clr = client.delete("/history/", headers=headers)
    assert clr.status_code == 200
    assert client.get("/history/", headers=headers).json()["total"] == 0

    acc_del = client.delete("/profile/", headers=headers)
    assert acc_del.status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_edge_cases_digits_symbols_and_empty_inputs(client: TestClient):
    """Ensure figures-only, symbol-only, and blank entries are cleanly rejected with 422."""
    headers = _auth_headers(client, "edge_cases@example.com")

    for bad_text in ["12345", "9876543210", "??? !!! ---", "   \n\t  "]:
        res = client.post("/sentiment/analyze", json={"text": bad_text}, headers=headers)
        assert res.status_code == 422, f"Expected 422 for {bad_text!r}, got {res.status_code}"

    # CSV with strictly numeric rows
    bad_csv = b"text\n12345\n67890\n"
    res_csv = client.post(
        "/sentiment/analyze-file",
        files={"file": ("numbers.csv", io.BytesIO(bad_csv), "application/octet-stream")},
        data={"csv_column": "text"},
        headers=headers,
    )
    assert res_csv.status_code == 422


def test_uncertainty_guardrail_logic():
    clf = get_emotion_classifier()

    conf, flag, note = clf._evaluate_uncertainty({"joy": 0.25, "sadness": 0.10})
    assert conf == 0.25
    assert flag is True
    assert "Low" in note

    conf2, flag2, note2 = clf._evaluate_uncertainty({"joy": 0.52, "surprise": 0.48})
    assert flag2 is True
    assert "Mixed" in note2

    conf3, flag3, note3 = clf._evaluate_uncertainty({"joy": 0.85, "neutral": 0.10})
    assert conf3 == 0.85
    assert flag3 is False
    assert note3 == ""


def test_batched_inference_and_export_builders():
    clf = get_emotion_classifier()
    texts = ["I am so happy today!", "", "I am terrified about the crash."]
    res = clf.classify_many(texts, batch_size=2)
    assert len(res) == 3
    assert res[0]["dominant_emotion"] == "joy"
    assert res[1]["uncertainty_flag"] is True
    assert res[2]["dominant_emotion"] == "fear"

    assert format_emotion_display("neutral") == "Calm"
    assert format_emotion_display("joy") == "Joy"

    sample_items = [
        {
            "id": 101,
            "created_at": "2026-12-01T10:00:00",
            "source_type": "text",
            "dominant_emotion": "neutral",
            "sentiment_label": "Neutral",
            "compound_score": 0.02,
            "original_text": "Quiet and steady afternoon working on tasks.",
        }
    ]
    csv_bytes = build_history_csv(sample_items)
    assert b"Calm" in csv_bytes
    pdf_bytes = build_summary_pdf(sample_items, user_name="Tester")
    assert pdf_bytes.startswith(b"%PDF-")


def test_cli_analyze_and_export_json_and_csv(tmp_path: Path):
    out_json = tmp_path / "cli_out.json"
    rc1 = cli_main(["analyze", "--text", "I feel worried today about the exam.", "--output", str(out_json)])
    assert rc1 == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert "emotions" in data[0]
    assert len(data[0]["recommendations"]) == 3

    in_csv = tmp_path / "sample.csv"
    in_csv.write_text("entry\nHappy about progress!\nFrustrated by delays.\n", encoding="utf-8")
    out_csv = tmp_path / "cli_report.csv"
    rc2 = cli_main(["analyze", "--file", str(in_csv), "--column", "entry", "--output", str(out_csv)])
    assert rc2 == 0
    assert out_csv.exists()
    assert "Happy about progress!" in out_csv.read_text(encoding="utf-8")
