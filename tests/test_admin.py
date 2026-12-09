"""
test_admin.py – Tests for administrator role isolation, setup-key registration,
rejected-recommendations analytics, user directory, audit trail, API metrics, and benchmark UI endpoint.
"""

from fastapi.testclient import TestClient


def _register_user(client: TestClient, email: str = "regular@example.com", name: str = "Regular User") -> str:
    client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    res = client.post("/auth/login", json={"email": email, "password": "password123"})
    return res.json()["access_token"]


def _register_admin(client: TestClient, monkeypatch, email: str = "admin_test@example.com") -> str:
    monkeypatch.setenv("ADMIN_SETUP_KEY", "test-secret-admin-key")
    res = client.post(
        "/auth/register-admin",
        json={
            "name": "Admin User",
            "email": email,
            "password": "password123",
            "admin_setup_key": "test-secret-admin-key",
        },
    )
    assert res.status_code == 201
    assert res.json()["role"] == "admin"
    login_res = client.post("/auth/login", json={"email": email, "password": "password123"})
    return login_res.json()["access_token"]


def test_non_admin_blocked_from_admin_routes(client: TestClient):
    user_token = _register_user(client, "nonadmin@example.com")
    headers = {"Authorization": f"Bearer {user_token}"}

    for method, path in [
        ("GET", "/admin/overview"),
        ("GET", "/admin/rejected-recommendations"),
        ("GET", "/admin/users"),
        ("GET", "/admin/audit-trail"),
        ("GET", "/admin/model-metrics"),
        ("GET", "/admin/api-metrics"),
    ]:
        res = client.request(method, path, headers=headers)
        assert res.status_code == 403, f"Expected 403 for {path}, got {res.status_code}"

    bench_res = client.post("/admin/benchmark", json={"entries": 10}, headers=headers)
    assert bench_res.status_code == 403


def test_register_admin_rejects_invalid_setup_key(client: TestClient, monkeypatch):
    monkeypatch.setenv("ADMIN_SETUP_KEY", "correct-key")
    res = client.post(
        "/auth/register-admin",
        json={
            "name": "Bad Admin",
            "email": "bad_admin@example.com",
            "password": "password123",
            "admin_setup_key": "wrong-key",
        },
    )
    assert res.status_code == 403


def test_admin_emails_env_auto_promotes_user(client: TestClient, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "promoted_admin@example.com")
    res = client.post(
        "/auth/register",
        json={"name": "Promoted Admin", "email": "promoted_admin@example.com", "password": "password123"},
    )
    assert res.status_code == 201
    assert res.json()["role"] == "admin"


def test_admin_dashboard_overview_rejected_audit_metrics_and_benchmark(client: TestClient, monkeypatch):
    # 1. Create a standard user who analyzes text and rejects one recommendation
    user_token = _register_user(client, "pilot_member@example.com", name="Pilot Member")
    u_hdr = {"Authorization": f"Bearer {user_token}"}

    an = client.post(
        "/sentiment/analyze",
        json={"text": "I feel worried and overwhelmed about the deadline today."},
        headers=u_hdr,
    )
    assert an.status_code == 200
    hid = an.json()["results"][0]["saved_history_id"]

    recs = client.post("/recommend", json={"analysis_id": hid, "limit": 3}, headers=u_hdr).json()["recommendations"]
    assert client.post(
        f"/recommendations/{recs[0]['id']}/feedback",
        json={"status": "accepted"},
        headers=u_hdr,
    ).status_code == 200
    assert client.post(
        f"/recommendations/{recs[1]['id']}/feedback",
        json={"status": "rejected"},
        headers=u_hdr,
    ).status_code == 200

    # 2. Authenticate as Admin
    admin_token = _register_admin(client, monkeypatch, "ops_admin@example.com")
    a_hdr = {"Authorization": f"Bearer {admin_token}"}

    # Overview & Team Sentiment Moving Average
    ov = client.get("/admin/overview?timeframe=7d", headers=a_hdr)
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["privacy_redacted"] is True
    assert ov_data["timeframe"] == "7d"
    assert ov_data["total_users"] >= 2
    assert ov_data["total_analyses"] >= 1
    assert ov_data["accepted_count"] == 1
    assert ov_data["rejected_count"] == 1
    assert ov_data["acceptance_rate"] == 50.0
    assert "team_pulse_index" in ov_data
    assert "burnout_risk_pct" in ov_data
    assert len(ov_data["daily_trends_30d"]) >= 1
    assert len(ov_data["team_sentiment_14d"]) >= 1
    assert "moving_avg_compound" in ov_data["team_sentiment_14d"][0]

    # Rejected Recommendations Monitor (PII & journal excerpt redacted)
    rej = client.get("/admin/rejected-recommendations", headers=a_hdr)
    assert rej.status_code == 200
    rej_data = rej.json()
    assert rej_data["privacy_redacted"] is True
    assert rej_data["total_rejected"] == 1
    assert len(rej_data["summary_by_suggestion"]) == 1
    assert rej_data["recent_rejected"][0]["user_email"] == "[Redacted]"
    assert rej_data["recent_rejected"][0]["analysis_excerpt"].startswith("[Redacted")

    # User Directory (PII redacted & never exposes password hashes)
    users_res = client.get("/admin/users", headers=a_hdr)
    assert users_res.status_code == 200
    users_list = users_res.json()["users"]
    assert len(users_list) >= 2
    for u in users_list:
        assert u["name"] == "[Redacted]"
        assert u["email"] == "[Redacted]"
        assert "password_hash" not in u
        assert "password" not in u

    # Audit Trail (PII & private journal text redacted)
    audit_res = client.get("/admin/audit-trail", headers=a_hdr)
    assert audit_res.status_code == 200
    audit_items = audit_res.json()["items"]
    assert len(audit_items) >= 1
    assert audit_items[0]["user_email"] == "[Redacted]"
    assert audit_items[0]["text_excerpt"].startswith("[Redacted")
    assert audit_items[0]["recs_accepted"] == 1
    assert audit_items[0]["recs_rejected"] == 1

    # Model Performance Metrics
    mm_res = client.get("/admin/model-metrics", headers=a_hdr)
    assert mm_res.status_code == 200
    mm_data = mm_res.json()
    assert mm_data["base_model"] == "distilbert-base-uncased"
    assert "joy" in mm_data["per_class_metrics"]
    assert "optimal_thresholds" in mm_data

    # API Performance Metrics
    met_res = client.get("/admin/api-metrics", headers=a_hdr)
    assert met_res.status_code == 200
    assert met_res.json()["total_requests"] >= 1

    # Built-In Benchmark Endpoint
    bench_res = client.post("/admin/benchmark", json={"entries": 10}, headers=a_hdr)
    assert bench_res.status_code == 200
    bdata = bench_res.json()
    assert bdata["num_entries"] == 10
    assert bdata["target_met"] is True
