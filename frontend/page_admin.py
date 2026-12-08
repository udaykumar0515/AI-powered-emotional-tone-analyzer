"""
page_admin.py – Detached Administrator Governance Portal for MoodMentor.
Provides 5 dedicated top-level pages:
  - render_overview()      : Platform analytics, timeframe filter, Team Sentiment Moving Average vs Distress Boundary, daily usage, emotion insights
  - render_feedback()      : Unsatisfied & rejected recommendations monitor (privacy-redacted)
  - render_users_audit()   : Privacy-redacted user directory & end-to-end audit trail
  - render_model_metrics() : Evaluation report (Micro/Macro F1, per-emotion table, calibrated thresholds, confusion pairs)
  - render_api_benchmark() : Live API latency monitoring + latency profile bars + in-UI benchmark runner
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
        st.warning("Please sign in via Admin Login to access the Admin Portal.")
        st.session_state.page = "home"
        st.rerun()
        return False

    user = st.session_state.user or {}
    if user.get("role") != "admin":
        st.error("Administrator privileges are required to access the Admin Portal.")
        st.session_state.page = "dashboard"
        st.rerun()
        return False
    return True


def _render_privacy_banner(t: dict, note: str) -> None:
    accent = "#c06c84" if t["is_dark"] else "#4a2545"
    _render_html(
        f"""
<div style="background: {t['box_bg']}; border: 1px solid {t['box_border']}; border-left: 4px solid {accent}; border-radius: 10px; padding: 10px 14px; margin-bottom: 1rem; font-size: 0.87rem; color: {t['text_secondary']};">
    <strong style="color: {t['heading_color']};">🔒 Privacy Protection Active:</strong> {note}
</div>
"""
    )


def _render_team_sentiment_moving_avg_svg(series: list[dict], t: dict) -> None:
    """Render Team Sentiment Moving Average (-1.0 to +1.0) vs Distress Boundary (-0.05)."""
    if not series:
        st.info("No sentiment time-series data available in the selected window.")
        return

    w, h = 620, 185
    pad_l, pad_r, pad_t, pad_b = 56, 20, 18, 28
    inner_w = w - pad_l - pad_r
    inner_h = h - pad_t - pad_b

    def _y(val: float) -> float:
        clamped = max(-1.0, min(1.0, float(val)))
        return pad_t + ((1.0 - clamped) / 2.0) * inner_h

    y_zero = _y(0.0)
    y_pos_thresh = _y(0.05)
    y_distress = _y(-0.05)
    y_bot = _y(-1.0)

    n = len(series)
    daily_pts = []
    ma_pts = []
    circles = []
    for idx, d in enumerate(series):
        x = pad_l + (idx / max(1, n - 1)) * inner_w if n > 1 else pad_l + inner_w / 2.0
        daily_val = float(d.get("avg_compound", 0.0))
        ma_val = float(d.get("moving_avg_compound", 0.0))
        yd = _y(daily_val)
        ym = _y(ma_val)
        daily_pts.append(f"{x:.1f},{yd:.1f}")
        ma_pts.append(f"{x:.1f},{ym:.1f}")
        dot_col = t["comp_pos"] if ma_val >= 0.05 else (t["comp_neg"] if ma_val <= -0.05 else t["comp_neu"])
        circles.append(
            f'<circle cx="{x:.1f}" cy="{ym:.1f}" r="4.5" fill="{dot_col}" stroke="{t["box_bg"]}" stroke-width="1.5">'
            f'<title>{d["date"]} | Daily Avg: {daily_val:+.3f} | Moving Avg: {ma_val:+.3f} ({d.get("analyses", 0)} entries)</title></circle>'
        )

    ma_line_col = "#c06c84" if t["is_dark"] else "#4a2545"
    daily_line_col = "#64748b" if t["is_dark"] else "#94a3b8"
    distress_col = t["comp_neg"]
    pos_col = t["comp_pos"]
    grid_col = t["box_border"]
    label_col = t["text_muted"]

    # Distress zone subtle shading (-0.05 down to -1.0)
    distress_fill = "rgba(239, 68, 68, 0.08)" if t["is_dark"] else "rgba(185, 28, 28, 0.06)"

    latest_ma = float(series[-1].get("moving_avg_compound", 0.0))
    status_label = (
        "Healthy / Positive Zone" if latest_ma >= 0.05
        else ("Distress Watch Zone (<= -0.05)" if latest_ma <= -0.05 else "Neutral / Balanced Zone")
    )
    status_col = pos_col if latest_ma >= 0.05 else (distress_col if latest_ma <= -0.05 else t["comp_neu"])

    svg = f"""
<div style="background-color: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 12px; padding: 14px 16px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; flex-wrap: wrap; gap: 8px;">
        <div style="font-size: 0.84rem; color: {t['text_secondary']}; font-weight: 600;">
            Moving Average Trend vs. Distress Boundary (-0.05)
        </div>
        <div style="font-size: 0.82rem; font-weight: 700; color: {status_col};">
            Latest Moving Avg: {latest_ma:+.3f} ({status_label})
        </div>
    </div>
    <svg viewBox="0 0 {w} {h}" style="width: 100%; height: 195px; display: block;">
        <rect x="{pad_l}" y="{y_distress:.1f}" width="{inner_w}" height="{max(1.0, y_bot - y_distress):.1f}" fill="{distress_fill}" />
        <line x1="{pad_l}" y1="{pad_t}" x2="{w - pad_r}" y2="{pad_t}" stroke="{grid_col}" stroke-dasharray="3,3" stroke-width="1" />
        <line x1="{pad_l}" y1="{y_pos_thresh:.1f}" x2="{w - pad_r}" y2="{y_pos_thresh:.1f}" stroke="{pos_col}" stroke-dasharray="4,3" stroke-width="1" opacity="0.7" />
        <line x1="{pad_l}" y1="{y_zero:.1f}" x2="{w - pad_r}" y2="{y_zero:.1f}" stroke="{grid_col}" stroke-width="1.2" />
        <line x1="{pad_l}" y1="{y_distress:.1f}" x2="{w - pad_r}" y2="{y_distress:.1f}" stroke="{distress_col}" stroke-dasharray="5,3" stroke-width="1.4" />
        <line x1="{pad_l}" y1="{y_bot:.1f}" x2="{w - pad_r}" y2="{y_bot:.1f}" stroke="{grid_col}" stroke-dasharray="3,3" stroke-width="1" />
        <text x="6" y="{pad_t + 4}" font-size="10" fill="{label_col}">+1.00</text>
        <text x="6" y="{y_zero + 4:.1f}" font-size="10" fill="{label_col}">0.00</text>
        <text x="6" y="{y_distress + 10:.1f}" font-size="9.5" font-weight="700" fill="{distress_col}">-0.05</text>
        <text x="6" y="{y_bot:.1f}" font-size="10" fill="{label_col}">-1.00</text>
        <polyline fill="none" stroke="{daily_line_col}" stroke-width="1.5" stroke-dasharray="3,3" points="{" ".join(daily_pts)}" opacity="0.75" />
        <polyline fill="none" stroke="{ma_line_col}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round" points="{" ".join(ma_pts)}" />
        {"".join(circles)}
        <text x="{pad_l}" y="{h - 6}" font-size="10" fill="{label_col}">{series[0]['date']}</text>
        <text x="{w - pad_r}" y="{h - 6}" font-size="10" text-anchor="end" fill="{label_col}">{series[-1]['date']}</text>
    </svg>
    <div style="display: flex; gap: 16px; font-size: 0.76rem; color: {t['text_muted']}; margin-top: 4px; flex-wrap: wrap;">
        <span>━ Moving Avg (7-day window)</span>
        <span>╌ Daily Mean Polarity</span>
        <span style="color: {distress_col};">╌ Distress Boundary (-0.05)</span>
        <span style="color: {pos_col};">╌ Positive Threshold (+0.05)</span>
    </div>
</div>
"""
    _render_html(svg)


def _render_daily_trends_card(days: list[dict], t: dict) -> None:
    """Render clean daily volume & feedback breakdown card + SVG bar chart."""
    if not days:
        st.info("No activity recorded in the selected window.")
        return

    max_val = max((d.get("analyses", 0) for d in days), default=1) or 1
    w, h, pad_x, pad_y = 560, 140, 18, 18
    inner_w = w - 2 * pad_x
    inner_h = h - 2 * pad_y
    n = len(days)
    slot_w = inner_w / max(1, n)
    bar_w = max(10.0, min(32.0, slot_w * 0.58))
    bar_col = t["accent"] if not t["is_dark"] else "#c06c84"
    grid_col = t["box_border"]

    bars_svg = []
    for idx, d in enumerate(days):
        cnt = int(d.get("analyses", 0))
        bar_h = (cnt / max_val) * inner_h
        x = pad_x + idx * slot_w + (slot_w - bar_w) / 2.0
        y = pad_y + (inner_h - bar_h)
        bars_svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{max(3.0, bar_h):.1f}" '
            f'rx="3" fill="{bar_col}">'
            f'<title>{d["date"]}: {cnt} analyses | {d.get("accepted", 0)} accepted | {d.get("rejected", 0)} rejected</title></rect>'
        )

    svg = f"""
<div style="background-color: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 10px; padding: 12px 14px; margin-bottom: 0.75rem;">
    <svg viewBox="0 0 {w} {h}" style="width: 100%; height: 145px; display: block;">
        <line x1="{pad_x}" y1="{pad_y}" x2="{w - pad_x}" y2="{pad_y}" stroke="{grid_col}" stroke-dasharray="3,3" stroke-width="1" />
        <line x1="{pad_x}" y1="{h - pad_y}" x2="{w - pad_x}" y2="{h - pad_y}" stroke="{grid_col}" stroke-width="1.2" />
        {"".join(bars_svg)}
    </svg>
    <div style="display: flex; justify-content: space-between; font-size: 0.76rem; color: {t['text_muted']}; margin-top: 4px;">
        <span>Start: {days[0]['date']}</span>
        <span>Peak: {max_val} analyses/day ({len(days)} active days)</span>
        <span>Latest: {days[-1]['date']}</span>
    </div>
</div>
"""
    _render_html(svg)

    rows = [
        {
            "Date": d["date"],
            "Analyses": d.get("analyses", 0),
            "Accepted": d.get("accepted", 0),
            "Rejected": d.get("rejected", 0),
            "Avg Compound": f"{float(d.get('avg_compound', 0.0)):+.3f}",
            "Moving Avg": f"{float(d.get('moving_avg_compound', 0.0)):+.3f}",
        }
        for d in reversed(days)
    ]
    _render_html(build_themed_table_html(rows, t, max_height_px=210))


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


# ── Page 1: Admin Overview & Team Sentiment Moving Average ────────────────────

def render_overview() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token
    user = st.session_state.user or {}

    _render_html(
        f"""
<div class="welcome-card">
    <h2 style="margin: 0; color: {t['heading_color']};">🛡️ Admin Governance &amp; Platform Analytics</h2>
    <p style="margin: 6px 0 0 0; color: {t['text_secondary']}; font-size: 0.96rem;">
        Signed in as Administrator <strong>{user.get('email', '')}</strong> — detached governance portal monitoring
        platform health, team sentiment pulse, recommendation adoption, and model quality.
    </p>
</div>
"""
    )

    _render_privacy_banner(
        t,
        "Aggregated telemetry only. No private user names, emails, or reflection texts are surfaced in Admin analytics.",
    )

    tf_col1, tf_col2 = st.columns([2.2, 1.0], vertical_alignment="center")
    with tf_col1:
        tf_label = st.radio(
            "Analytics Window",
            options=["7 Days", "30 Days", "All Time"],
            index=1,
            horizontal=True,
            key="adm_ov_timeframe",
        )
    tf_map = {"7 Days": "7d", "30 Days": "30d", "All Time": "all"}
    tf_key = tf_map[tf_label]

    ov_resp = api_client.get_admin_overview(token, timeframe=tf_key)
    if ov_resp.get("status_code") == 401:
        st.error("Session expired. Please sign in again.")
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "home"
        st.rerun()
        return
    if ov_resp.get("status_code") != 200:
        st.error(ov_resp.get("data", {}).get("detail", "Could not load admin overview."))
        return

    ov = ov_resp["data"]

    with tf_col2:
        if st.button("🔄 Refresh Telemetry", key="adm_refresh_btn", use_container_width=True):
            st.rerun()

    # Row 1: 5 Rich Governance KPIs
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Registered Users</div>
    <div class="stat-value">{ov.get('total_users', 0)}</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('active_users_7d', 0)} active (7d) • {ov.get('active_users_30d', 0)} (30d)</div>
</div>
"""
        )
    with c2:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Saved Analyses</div>
    <div class="stat-value">{ov.get('analyses_period', 0)}</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('total_analyses', 0)} lifetime • {ov.get('avg_analyses_per_user', 0):.1f}/member</div>
</div>
"""
        )
    with c3:
        pulse = float(ov.get("team_pulse_index", 50.0))
        mean_c = float(ov.get("mean_compound_score", 0.0))
        pulse_col = t["comp_pos"] if mean_c >= 0.05 else (t["comp_neg"] if mean_c <= -0.05 else t["heading_color"])
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Team Pulse Index</div>
    <div class="stat-value" style="color: {pulse_col};">{pulse:.1f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']}; margin-top: 2px;">Mean compound: {mean_c:+.3f}</div>
</div>
"""
        )
    with c4:
        risk_pct = float(ov.get("burnout_risk_pct", 0.0))
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Distress Share</div>
    <div class="stat-value" style="color: {t['neg_text'] if risk_pct > 45 else t['heading_color']};">{risk_pct:.1f}%</div>
    <div style="font-size: 0.75rem; color: {t['neg_text']}; margin-top: 2px;">{ov.get('crisis_flagged_count', 0)} crisis • {ov.get('low_confidence_count', 0)} low-conf</div>
</div>
"""
        )
    with c5:
        acc_rate = float(ov.get("acceptance_rate", 0.0))
        rate_col = "#2d6a4f" if ov.get("target_met") else t["heading_color"]
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Adoption Rate</div>
    <div class="stat-value" style="color: {rate_col};">{acc_rate:.1f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']}; margin-top: 2px;">{ov.get('accepted_count', 0)} accepted • {ov.get('rejected_count', 0)} rejected</div>
</div>
"""
        )

    st.markdown("<div style='height: 1.15rem;'></div>", unsafe_allow_html=True)

    # Full-width Team Sentiment Moving Average vs Distress Boundary
    st.markdown("### 📈 Team Sentiment Moving Average vs. Distress Boundary")
    _render_team_sentiment_moving_avg_svg(ov.get("team_sentiment_14d", []), t)

    st.markdown("<div style='height: 1.15rem;'></div>", unsafe_allow_html=True)

    col_emo, col_trend = st.columns([0.95, 1.35])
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

        sent_dist = ov.get("sentiment_distribution", {})
        _render_html(
            f"""
<div style="background: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 10px; padding: 12px 14px; margin-top: 12px; font-size: 0.85rem;">
    <div style="font-weight: 700; color: {t['heading_color']}; margin-bottom: 6px;">Polarity &amp; Feedback Summary</div>
    <div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; color: {t['text_secondary']};">
        <span>🟢 Positive: <strong>{sent_dist.get('Positive', 0)}</strong></span>
        <span>🔴 Negative: <strong>{sent_dist.get('Negative', 0)}</strong></span>
        <span>⚪ Neutral: <strong>{sent_dist.get('Neutral', 0)}</strong></span>
        <span>⏳ Pending Recs: <strong>{ov.get('pending_count', 0)}</strong></span>
    </div>
</div>
"""
        )

    with col_trend:
        st.markdown(f"### Daily Usage & Feedback ({tf_label})")
        _render_daily_trends_card(ov.get("daily_trends", []), t)


# ── Page 2: Unsatisfied & Rejected Recommendations ────────────────────────────

def render_feedback() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token

    st.markdown("## 👎 Unsatisfied & Rejected Recommendations Monitor")
    st.caption(
        "Evaluate which wellness suggestions users rejected to improve catalog relevance and mapping quality."
    )
    _render_privacy_banner(
        t,
        "User identities and raw private reflection excerpts are automatically masked (`[Redacted]`).",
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
    if rej_resp.get("status_code") != 200:
        st.error("Failed to fetch rejected recommendations.")
        return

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

    st.markdown("#### Recent Rejected Recommendation Log (Redacted)")
    recent_rej = rdata.get("recent_rejected", [])
    if recent_rej:
        log_rows = [
            {
                "Feedback ID": r["feedback_id"],
                "User ID": f"User #{r['user_id']}",
                "Identity": r["user_email"],
                "Suggestion": r["title"],
                "Category": r["category"],
                "Trigger": format_emotion_display(r["emotion_trigger"]),
                "Journal Text": r["analysis_excerpt"] or "[Redacted]",
                "Rejected At": (r.get("rejected_at") or "")[:16].replace("T", " "),
            }
            for r in recent_rej
        ]
        _render_html(build_themed_table_html(log_rows, t))
    else:
        st.info("No rejected items match the active filters.")


# ── Page 3: Privacy-Redacted Users Directory & Audit Trail ────────────────────

def render_users_audit() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token

    st.markdown("## 👥 Anonymized User Directory & Audit Trail")
    _render_privacy_banner(
        t,
        "Personal names, email addresses, and raw journal texts are redacted on the server before leaving the API.",
    )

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
                "Occupation": u.get("occupation") or "—",
                "Wellness Goal": u.get("wellness_goal") or "—",
                "Analyses": u["analyses_count"],
                "Accepted": u["accepted_habits_count"],
                "Rejected": u["rejected_count"],
                "Last Active": (u.get("last_active_at") or "—")[:10],
            }
            for u in users_list
        ]
        _render_html(build_themed_table_html(user_rows, t))
    else:
        st.error("Could not load user directory.")

    st.markdown("---")
    st.markdown("### Privacy-Redacted Analysis Audit Trail")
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
                    "📥 Export Redacted Audit CSV",
                    data=_audit_to_csv(audit_items),
                    file_name="moodmentor_redacted_audit_trail.csv",
                    mime="text/csv",
                    key="adm_dl_audit",
                    use_container_width=True,
                )
        if audit_items:
            audit_rows = [
                {
                    "Analysis ID": r["analysis_id"],
                    "User": f"User #{r['user_id']} ({r['user_email']})",
                    "Source": r["source_type"],
                    "Emotion": format_emotion_display(r["dominant_emotion"]),
                    "Conf %": f"{int(r['top_confidence'] * 100)}%",
                    "Uncertain": "Yes" if r["uncertainty_flag"] else "No",
                    "Crisis": "YES" if r["crisis_flag"] else "No",
                    "Polarity": r["sentiment_label"],
                    "Compound": f"{float(r['compound_score']):+.3f}",
                    "Recs (Acc/Rej)": f"{r['recs_accepted']}/{r['recs_rejected']}",
                    "Journal Text": r["text_excerpt"],
                    "Timestamp": (r.get("created_at") or "")[:16].replace("T", " "),
                }
                for r in audit_items
            ]
            _render_html(build_themed_table_html(audit_rows, t))
        else:
            st.info("No audit trail entries match the active filters.")
    else:
        st.error("Could not load audit trail.")


# ── Page 4: Model Performance & Evaluation Metrics ────────────────────────────

def render_model_metrics() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token

    mm_resp = api_client.get_admin_model_metrics(token)
    if mm_resp.get("status_code") != 200:
        st.error("Could not load model evaluation metrics.")
        return

    m = mm_resp["data"]
    st.markdown("## 🧠 Model Performance & Evaluation Specs")
    st.caption(
        f"Architecture: `{m.get('base_model', 'distilbert-base-uncased')}` • Best Epoch: `{m.get('best_epoch', 1)}` • "
        f"Test Loss: `{m.get('test_loss', 0.0):.4f}` • 6 Canonical Multi-Label Emotion Classes"
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Test Macro F1</div>
    <div class="stat-value" style="color: #2d6a4f;">{m.get('test_macro_f1', 0.0) * 100:.2f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']};">Target: ≥ 65%</div>
</div>
"""
        )
    with k2:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Test Micro F1</div>
    <div class="stat-value">{m.get('test_micro_f1', 0.0) * 100:.2f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']};">Macro Recall: {m.get('test_macro_recall', 0.0) * 100:.1f}%</div>
</div>
"""
        )
    with k3:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Exact Match Accuracy</div>
    <div class="stat-value">{m.get('exact_match_accuracy', 0.0) * 100:.1f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']};">Macro Precision: {m.get('test_macro_precision', 0.0) * 100:.1f}%</div>
</div>
"""
        )
    with k4:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Hamming Loss</div>
    <div class="stat-value">{m.get('hamming_loss', 0.0):.4f}</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']};">Lower is better</div>
</div>
"""
        )

    st.markdown("<div style='height: 1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown("### Per-Emotion Classification Report & Calibrated Thresholds")
    per_class = m.get("per_class_metrics", {})
    thresholds = m.get("optimal_thresholds", {})

    cls_rows = []
    for key in ["joy", "sadness", "anger", "fear", "surprise", "neutral", "micro avg", "macro avg", "weighted avg"]:
        entry = per_class.get(key)
        if not entry:
            continue
        disp = format_emotion_display(key) if key in ("joy", "sadness", "anger", "fear", "surprise", "neutral") else key.title()
        thresh = thresholds.get(key)
        cls_rows.append(
            {
                "Emotion / Aggregate": disp,
                "Precision": f"{entry.get('precision', 0.0) * 100:.2f}%",
                "Recall": f"{entry.get('recall', 0.0) * 100:.2f}%",
                "F1-Score": f"{entry.get('f1-score', 0.0) * 100:.2f}%",
                "Test Support": int(entry.get("support", 0)),
                "Calibrated Threshold": f"{thresh:.2f}" if isinstance(thresh, (int, float)) else "—",
            }
        )
    _render_html(build_themed_table_html(cls_rows, t, max_height_px=380))

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
    mc_left, mc_right = st.columns([1.25, 0.95])
    with mc_left:
        st.markdown("### Cross-Model Comparison")
        comp = m.get("comparison_models", [])
        if comp:
            comp_rows = [
                {
                    "Model": c.get("model", ""),
                    "Type": c.get("type", ""),
                    "Params": c.get("parameters", ""),
                    "Latency": c.get("latency_ms", ""),
                    "Macro F1": c.get("macro_f1", ""),
                    "Polarity Acc": c.get("semeval_polarity_acc", ""),
                }
                for c in comp
            ]
            _render_html(build_themed_table_html(comp_rows, t, max_height_px=260))
    with mc_right:
        st.markdown("### Top Observed Confusion Pairs")
        conf_pairs = m.get("confusion_pairs", {})
        if conf_pairs:
            conf_rows = [
                {"Confusion Pair": pair, "Count": count}
                for pair, count in conf_pairs.items()
            ]
            _render_html(build_themed_table_html(conf_rows, t, max_height_px=260))


# ── Page 5: API Metrics & Live Throughput Benchmark Runner ────────────────────

def render_api_benchmark() -> None:
    if not _require_admin():
        return

    t = get_current_theme()
    token = st.session_state.token

    st.markdown("## ⚡ Live API Performance Monitoring & Benchmark")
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

            # Visual Latency Profile bars
            st.markdown("#### Endpoint Avg Latency Profile")
            max_ms = max((float(e["avg_ms"]) for e in eps), default=1.0) or 1.0
            accent_col = "#c06c84" if t["is_dark"] else "#4a2545"
            bars = []
            for e in eps[:10]:
                avg_ms = float(e["avg_ms"])
                pct = max(3, min(100, int((avg_ms / max_ms) * 100)))
                bars.append(
                    f"""
<div style="margin-bottom: 8px;">
    <div style="display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 2px;">
        <span style="font-weight: 600; color: {t['text_primary']};">{e['endpoint']}</span>
        <span style="font-weight: 700; color: {accent_col};">{avg_ms:.1f} ms avg ({e['count']} calls)</span>
    </div>
    <div style="background: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 5px; height: 7px; overflow: hidden;">
        <div style="background: {accent_col}; width: {pct}%; height: 100%;"></div>
    </div>
</div>
"""
                )
            _render_html("".join(bars))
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


def render() -> None:
    """Fallback entry point."""
    render_overview()
