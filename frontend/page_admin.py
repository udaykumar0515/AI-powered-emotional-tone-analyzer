"""
page_admin.py – Administrator monitoring, rejected-recommendation insights, user directory,
audit trails, API latency metrics, and in-UI throughput benchmark runner.
"""

import csv
import io
import streamlit as st
from frontend import api_client
from frontend.export_utils import build_themed_table_html, format_emotion_display
from frontend.theme import get_current_theme


def _render_html(html: str) -> None:
    cleaned = "\n".join(line.strip() for line in html.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


def _require_admin() -> bool:
    if not st.session_state.token:
        st.warning("Please sign in with an administrator account to view the Admin Dashboard.")
        if st.button("Go to login", key="admin_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False

    user = st.session_state.user or {}
    if user.get("role") != "admin":
        st.error("Administrator privileges are required to access this page.")
        if st.button("Back to Dashboard", key="admin_back_dash"):
            st.session_state.page = "dashboard"
            st.rerun()
        return False
    return True


def _render_daily_trends_card(days: list[dict], ov: dict, t: dict) -> None:
    """Render a clear, labeled 30-day daily activity breakdown matching MoodMentor bars."""
    if not days:
        st.info("No activity recorded in the last 30 days.")
        return

    is_dark = bool(t.get("is_dark", False))
    surface = "#1c1827" if is_dark else "#ffffff"
    border = "#362e45" if is_dark else "#eae5ef"
    track_bg = "#221d30" if is_dark else "#f6f3f9"
    fill_col = "#c06c84" if is_dark else "#4a2545"
    acc_col = "#86efac" if is_dark else "#2d6a4f"
    rej_col = "#fca5a5" if is_dark else "#b91c1c"

    ordered = list(reversed(days))  # most recent dates at top
    max_val = max((int(d.get("analyses", 0)) for d in ordered), default=1) or 1
    peak_day = max(ordered, key=lambda d: int(d.get("analyses", 0)))

    rows_html = []
    for d in ordered[:10]:
        cnt = int(d.get("analyses", 0))
        acc = int(d.get("accepted", 0))
        rej = int(d.get("rejected", 0))
        pct = int((cnt / max_val) * 100) if cnt > 0 else 0
        bar_pct = max(4, pct) if cnt > 0 else 0

        fb_parts = []
        if acc:
            fb_parts.append(f'<span style="color:{acc_col}; font-weight:600;">+{acc} accepted</span>')
        if rej:
            fb_parts.append(f'<span style="color:{rej_col}; font-weight:600;">-{rej} rejected</span>')
        fb_str = f" &nbsp;•&nbsp; {' • '.join(fb_parts)}" if fb_parts else ""

        rows_html.append(
            f'<div style="margin-bottom:11px;">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; font-size:0.86rem; margin-bottom:4px;">'
            f'<span style="font-weight:700; color:{t["text_primary"]};">{d["date"]}</span>'
            f'<span style="color:{t["text_secondary"]};"><strong>{cnt}</strong> {"analysis" if cnt == 1 else "analyses"}{fb_str}</span>'
            f'</div>'
            f'<div style="background:{track_bg}; border:1px solid {border}; border-radius:6px; height:9px; width:100%; overflow:hidden;">'
            f'<div style="background:{fill_col}; width:{bar_pct}%; height:100%; border-radius:6px;"></div>'
            f'</div></div>'
        )

    sent_dist = ov.get("sentiment_distribution", {})
    card_html = (
        f'<div style="background:{surface}; border:1px solid {border}; border-radius:12px; padding:1rem 1.2rem;">'
        f'<div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; '
        f'font-size:0.80rem; color:{t["text_muted"]}; padding-bottom:10px; margin-bottom:12px; border-bottom:1px solid {border};">'
        f'<span>Active Days (30d): <strong style="color:{t["heading_color"]};">{len(days)}</strong></span>'
        f'<span>Peak Day: <strong style="color:{t["heading_color"]};">{peak_day["date"]} ({peak_day.get("analyses", 0)})</strong></span>'
        f'<span>30d Total: <strong style="color:{t["heading_color"]};">{ov.get("analyses_30d", 0)}</strong></span>'
        f'</div>'
        f'{"".join(rows_html)}'
        f'<div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; '
        f'font-size:0.78rem; color:{t["text_muted"]}; padding-top:8px; margin-top:4px; border-top:1px solid {border};">'
        f'<span>Positive: <strong>{sent_dist.get("Positive", 0)}</strong></span>'
        f'<span>Negative: <strong>{sent_dist.get("Negative", 0)}</strong></span>'
        f'<span>Neutral: <strong>{sent_dist.get("Neutral", 0)}</strong></span>'
        f'<span>Pending Feedback: <strong>{ov.get("pending_count", 0)}</strong></span>'
        f'</div></div>'
    )
    _render_html(card_html)


def _audit_to_csv(items: list[dict]) -> bytes:
    buf = io.StringIO()
    fields = [
        "analysis_id",
        "created_at",
        "user_id",
        "user_name",
        "user_email",
        "source_type",
        "dominant_emotion",
        "top_confidence",
        "uncertainty_flag",
        "crisis_flag",
        "sentiment_label",
        "compound_score",
        "recs_total",
        "recs_accepted",
        "recs_rejected",
        "text_excerpt",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for row in items:
        out = dict(row)
        out["dominant_emotion"] = format_emotion_display(row.get("dominant_emotion", "neutral"))
        writer.writerow({k: out.get(k, "") for k in fields})
    return buf.getvalue().encode("utf-8")


def render() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token
    user = st.session_state.user or {}

    _render_html(
        f"""
<div class="welcome-card">
    <h2 style="margin: 0; color: {t['heading_color']};">🛡️ Admin Operations &amp; Quality Dashboard</h2>
    <p style="margin: 6px 0 0 0; color: {t['text_secondary']}; font-size: 0.96rem;">
        Signed in as Administrator <strong>{user.get('email', '')}</strong> — monitor platform usage,
        rejected recommendations, audit trails, API latency, and throughput benchmarks.
    </p>
</div>
"""
    )

    tab_overview, tab_rejected, tab_users_audit, tab_api_bench = st.tabs(
        [
            "📊 Overview & 30-Day Trends",
            "👎 Rejected Recommendations",
            "👥 Users & Audit Trail",
            "⚡ API Metrics & Benchmark",
        ]
    )

    # ── Tab 1: Overview & 30-Day Trends ───────────────────────────────────────
    with tab_overview:
        ov_resp = api_client.get_admin_overview(token)
        if ov_resp.get("status_code") == 401:
            st.error("Session expired. Please sign in again.")
            st.session_state.token = None
            st.session_state.page = "login"
            st.rerun()
            return
        if ov_resp.get("status_code") != 200:
            st.error(ov_resp.get("data", {}).get("detail", "Could not load admin overview."))
            return

        ov = ov_resp["data"]
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            _render_html(
                f"""
<div class="stat-card">
    <div class="stat-title">Registered Users</div>
    <div class="stat-value">{ov.get('total_users', 0)}</div>
    <div style="font-size: 0.76rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('active_users_30d', 0)} active in last 30d</div>
</div>
"""
            )
        with c2:
            _render_html(
                f"""
<div class="stat-card">
    <div class="stat-title">Saved Analyses</div>
    <div class="stat-value">{ov.get('total_analyses', 0)}</div>
    <div style="font-size: 0.76rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('analyses_30d', 0)} in last 30 days</div>
</div>
"""
            )
        with c3:
            acc_rate = ov.get("acceptance_rate", 0.0)
            rate_col = "#2d6a4f" if ov.get("target_met") else t["heading_color"]
            _render_html(
                f"""
<div class="stat-card">
    <div class="stat-title">Acceptance Rate</div>
    <div class="stat-value" style="color: {rate_col};">{acc_rate:.1f}%</div>
    <div style="font-size: 0.76rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('accepted_count', 0)} accepted • {ov.get('rejected_count', 0)} rejected</div>
</div>
"""
            )
        with c4:
            _render_html(
                f"""
<div class="stat-card">
    <div class="stat-title">Safety &amp; Low-Conf Flags</div>
    <div class="stat-value">{ov.get('low_confidence_count', 0)}</div>
    <div style="font-size: 0.76rem; color: {t['neg_text']}; margin-top: 2px;">{ov.get('crisis_flagged_count', 0)} crisis keyword flags</div>
</div>
"""
            )

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

        col_emo, col_trend = st.columns([1, 1.3])
        with col_emo:
            st.markdown("### Platform Emotion Insights")
            emo_dist = ov.get("emotion_distribution", {})
            total_emos = sum(emo_dist.values()) or 1
            for emo in ["joy", "neutral", "sadness", "anger", "fear", "surprise"]:
                cnt = emo_dist.get(emo, 0)
                pct = int((cnt / total_emos) * 100)
                theme = t["emo_themes"].get(emo, {"fill": "#4a2545", "track": "#ede7f1", "border": "#dfd3e7"})
                _render_html(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 3px; font-size: 0.88rem;">
        <span style="font-weight: 600; color: {t['text_primary']};">{format_emotion_display(emo)}</span>
        <span style="font-weight: 700; color: {theme['fill']};">{cnt} ({pct}%)</span>
    </div>
    <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 5px; height: 8px; width: 100%; overflow: hidden;">
        <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 5px;"></div>
    </div>
</div>
"""
                )

        with col_trend:
            st.markdown("### 30-Day Daily Usage Breakdown")
            _render_daily_trends_card(ov.get("daily_trends_30d", []), ov, t)

    # ── Tab 2: Unsatisfied / Rejected Recommendations ──────────────────────────
    with tab_rejected:
        st.markdown("### Unsatisfied & Rejected Recommendations Monitor")
        st.caption(
            "Track which wellness suggestions users rejected to evaluate recommendation quality and refine catalog mapping."
        )
        rf1, rf2 = st.columns(2)
        with rf1:
            rej_emo = st.selectbox(
                "Filter by Emotion Trigger",
                options=["All", "Joy", "Sadness", "Anger", "Fear", "Surprise", "Calm"],
                key="adm_rej_emo",
            )
        with rf2:
            rej_cat = st.selectbox(
                "Filter by Category",
                options=[
                    "All",
                    "Mindfulness",
                    "Physical Movement",
                    "Cognitive Reframing",
                    "Gratitude & Savoring",
                    "Interpersonal Communication",
                ],
                key="adm_rej_cat",
            )

        rej_resp = api_client.get_admin_rejected_recommendations(
            token, emotion=rej_emo, category=rej_cat
        )
        if rej_resp.get("status_code") == 200:
            rdata = rej_resp["data"]
            st.markdown(
                f"**Total Platform Rejections:** `{rdata.get('total_rejected', 0)}` &nbsp;|&nbsp; "
                f"**Matching Selection:** `{rdata.get('filtered_count', 0)}`"
            )

            scol1, scol2 = st.columns([1.3, 0.9])
            with scol1:
                st.markdown("#### Most Rejected Suggestions")
                by_sug = rdata.get("summary_by_suggestion", [])
                if by_sug:
                    sug_rows = [
                        {
                            "Title": s["title"],
                            "Category": s["category"],
                            "Trigger": format_emotion_display(s["emotion_trigger"]),
                            "Rejected": s["rejected_count"],
                            "Accepted": s["accepted_count"],
                            "Rejection %": f"{s['rejection_rate']:.1f}%",
                        }
                        for s in by_sug
                    ]
                    _render_html(build_themed_table_html(sug_rows, t))
                else:
                    st.info("No rejected recommendations recorded yet.")
            with scol2:
                st.markdown("#### Rejection Rate by Emotion")
                by_emo = rdata.get("summary_by_emotion", [])
                if by_emo:
                    emo_rows = [
                        {
                            "Emotion": format_emotion_display(e["emotion"]),
                            "Rejected": e["rejected_count"],
                            "Decided": e["total_decided"],
                            "Rejection %": f"{e['rejection_rate']:.1f}%",
                        }
                        for e in by_emo
                    ]
                    _render_html(build_themed_table_html(emo_rows, t))
                else:
                    st.info("No decision data recorded yet.")

            st.markdown("#### Recent Rejected Recommendation Log")
            recent_rej = rdata.get("recent_rejected", [])
            if recent_rej:
                log_rows = [
                    {
                        "Feedback ID": r["feedback_id"],
                        "User": r["user_email"],
                        "Suggestion": r["title"],
                        "Category": r["category"],
                        "Trigger": format_emotion_display(r["emotion_trigger"]),
                        "Reflection Excerpt": r["analysis_excerpt"] or "—",
                        "Rejected At": (r.get("rejected_at") or "")[:16].replace("T", " "),
                    }
                    for r in recent_rej
                ]
                _render_html(build_themed_table_html(log_rows, t))
        else:
            st.error("Failed to fetch rejected recommendations.")

    # ── Tab 3: Users Directory & End-to-End Audit Trail ───────────────────────
    with tab_users_audit:
        st.markdown("### Registered User Directory")
        u_resp = api_client.get_admin_users(token)
        if u_resp.get("status_code") == 200:
            users_list = u_resp["data"].get("users", [])
            user_rows = [
                {
                    "ID": u["id"],
                    "Name": u["name"],
                    "Email": u["email"],
                    "Role": u["role"].upper(),
                    "Age": u.get("age") or "—",
                    "Gender": u.get("gender") or "—",
                    "Analyses": u["analyses_count"],
                    "Accepted Habits": u["accepted_habits_count"],
                    "Rejected": u["rejected_count"],
                    "Joined": (u.get("created_at") or "")[:10],
                }
                for u in users_list
            ]
            _render_html(build_themed_table_html(user_rows, t))
        else:
            st.error("Could not load user directory.")

        st.markdown("---")
        st.markdown("### Journal History & Audit Trail")
        af1, af2, af3 = st.columns([1.4, 1.4, 1.2], vertical_alignment="bottom")
        with af1:
            audit_emo = st.selectbox(
                "Emotion Filter",
                options=["All", "Joy", "Sadness", "Anger", "Fear", "Surprise", "Calm"],
                key="adm_audit_emo",
            )
        with af2:
            flagged_only = st.checkbox("Show only flagged / low-confidence entries", key="adm_audit_flag")

        a_resp = api_client.get_admin_audit_trail(
            token, limit=100, emotion=audit_emo, flagged_only=flagged_only
        )
        if a_resp.get("status_code") == 200:
            audit_items = a_resp["data"].get("items", [])
            with af3:
                if audit_items:
                    st.download_button(
                        "📥 Export Audit CSV",
                        data=_audit_to_csv(audit_items),
                        file_name="moodmentor_admin_audit_trail.csv",
                        mime="text/csv",
                        key="adm_dl_audit",
                        use_container_width=True,
                    )
            if audit_items:
                audit_rows = [
                    {
                        "Analysis ID": r["analysis_id"],
                        "User": r["user_email"],
                        "Source": r["source_type"],
                        "Emotion": format_emotion_display(r["dominant_emotion"]),
                        "Conf %": f"{int(r['top_confidence'] * 100)}%",
                        "Uncertain": "Yes" if r["uncertainty_flag"] else "No",
                        "Crisis": "YES" if r["crisis_flag"] else "No",
                        "Polarity": r["sentiment_label"],
                        "Recs (Acc/Rej)": f"{r['recs_accepted']}/{r['recs_rejected']}",
                        "Text": r["text_excerpt"],
                        "Timestamp": (r.get("created_at") or "")[:16].replace("T", " "),
                    }
                    for r in audit_items
                ]
                _render_html(build_themed_table_html(audit_rows, t))
            else:
                st.info("No audit trail entries match the active filters.")

    # ── Tab 4: API Performance Monitoring & Benchmark Runner ──────────────────
    with tab_api_bench:
        st.markdown("### Live API Performance Monitoring")
        m_resp = api_client.get_admin_api_metrics(token)
        if m_resp.get("status_code") == 200:
            mdata = m_resp["data"]
            mc1, mc2, mc3, mc4 = st.columns(4)
            with mc1:
                _render_html(f'<div class="stat-card"><div class="stat-title">Uptime</div><div class="stat-value">{mdata.get("uptime_seconds", 0):.0f}s</div></div>')
            with mc2:
                _render_html(f'<div class="stat-card"><div class="stat-title">Total API Requests</div><div class="stat-value">{mdata.get("total_requests", 0)}</div></div>')
            with mc3:
                _render_html(f'<div class="stat-card"><div class="stat-title">Error Responses (4xx/5xx)</div><div class="stat-value">{mdata.get("error_requests", 0)}</div></div>')
            with mc4:
                _render_html(f'<div class="stat-card"><div class="stat-title">Error Rate</div><div class="stat-value">{mdata.get("error_rate_pct", 0.0):.2f}%</div></div>')

            st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
            eps = mdata.get("endpoints", [])
            if eps:
                ep_rows = [
                    {
                        "Endpoint": e["endpoint"],
                        "Requests": e["count"],
                        "Errors": e["errors"],
                        "Avg Latency (ms)": f"{e['avg_ms']:.2f}",
                        "Max Latency (ms)": f"{e['max_ms']:.2f}",
                        "Last Status": e["last_status"],
                    }
                    for e in eps
                ]
                _render_html(build_themed_table_html(ep_rows, t))
        else:
            st.error("Unable to fetch API performance metrics.")

        st.markdown("---")
        st.markdown("### Built-In Throughput Benchmark Runner")
        st.caption(
            "Verify end-to-end preprocessing, VADER, DistilBERT inference, and recommendation generation against the < 120s target."
        )
        bc1, bc2 = st.columns([1.2, 1.2], vertical_alignment="bottom")
        with bc1:
            bench_n = st.selectbox(
                "Entries to Benchmark",
                options=[10, 100, 250, 500],
                index=1,
                key="adm_bench_entries",
            )
        with bc2:
            run_bench = st.button("🚀 Run Live Benchmark", key="adm_run_bench_btn", use_container_width=True)

        if run_bench:
            with st.spinner(f"Running {bench_n}-entry pipeline benchmark…"):
                b_resp = api_client.run_admin_benchmark(token, entries=int(bench_n))
            if b_resp.get("status_code") == 200:
                st.session_state["adm_last_bench"] = b_resp["data"]
            else:
                st.error(b_resp.get("data", {}).get("detail", "Benchmark failed."))

        last_b = st.session_state.get("adm_last_bench")
        if last_b:
            rc1, rc2, rc3, rc4 = st.columns(4)
            with rc1:
                _render_html(f'<div class="stat-card"><div class="stat-title">Entries Processed</div><div class="stat-value">{last_b.get("num_entries", 0)}</div></div>')
            with rc2:
                _render_html(f'<div class="stat-card"><div class="stat-title">Total Time</div><div class="stat-value">{last_b.get("total_processing_seconds", 0)}s</div></div>')
            with rc3:
                _render_html(f'<div class="stat-card"><div class="stat-title">Throughput</div><div class="stat-value">{last_b.get("entries_per_second", 0)}/s</div></div>')
            with rc4:
                passed = last_b.get("target_met")
                col_p = "#2d6a4f" if passed else t["neg_text"]
                _render_html(f'<div class="stat-card"><div class="stat-title">Target (&lt;120s)</div><div class="stat-value" style="color:{col_p};">{"PASS" if passed else "FAIL"}</div></div>')

            bd = last_b.get("pipeline_breakdown_seconds", {})
            if bd:
                st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)
                bd_rows = [
                    {
                        "Pipeline Stage": k.replace("_", " ").title(),
                        "Duration (seconds)": f"{v:.3f}s",
                    }
                    for k, v in bd.items()
                ]
                _render_html(build_themed_table_html(bd_rows, t, max_height_px=220))
