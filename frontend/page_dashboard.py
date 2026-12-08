"""
page_dashboard.py – Authenticated wellness analytics, trend insights, and habits dashboard.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
import streamlit as st
from frontend import api_client
from frontend.export_utils import build_summary_pdf, format_emotion_display
from frontend.theme import get_current_theme


def _filter_by_timeframe(items: list[dict], tf_label: str) -> list[dict]:
    if tf_label == "All Time":
        return items
    days = 7 if tf_label == "7 Days" else 30
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    filtered = []
    for item in items:
        raw_ts = item.get("created_at") or ""
        try:
            dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if dt >= cutoff:
                filtered.append(item)
        except Exception:
            filtered.append(item)
    return filtered


def _require_auth() -> bool:
    if not st.session_state.token:
        st.warning("Please log in to access your MoodMentor dashboard.")
        if st.button("Go to login", key="dash_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_html(html: str) -> None:
    """Render HTML safely without triggering Markdown indented code block parsing."""
    cleaned = "\n".join(line.strip() for line in html.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


def _render_polarity_sparkline(vals: list[float], t: dict) -> None:
    """Render an inline SVG polarity trend chart (-1.0 to +1.0) without Altair dependency."""
    w, h, pad_x, pad_y = 440, 120, 16, 14
    n = len(vals)
    inner_w = w - 2 * pad_x
    inner_h = h - 2 * pad_y
    mid_y = pad_y + inner_h / 2.0

    pts = []
    circles = []
    for idx, v in enumerate(vals):
        clamped = max(-1.0, min(1.0, v))
        x = pad_x + (idx / max(1, n - 1)) * inner_w
        y = pad_y + ((1.0 - clamped) / 2.0) * inner_h
        pts.append(f"{x:.1f},{y:.1f}")
        dot_color = t["comp_pos"] if clamped >= 0.05 else (t["comp_neg"] if clamped <= -0.05 else t["comp_neu"])
        circles.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{dot_color}" stroke="{t["box_bg"]}" stroke-width="1.5">'
            f'<title>Entry #{idx + 1}: {clamped:+.2f}</title></circle>'
        )

    polyline_pts = " ".join(pts)
    line_col = t["accent"] if not t["is_dark"] else "#c06c84"
    grid_col = t["box_border"]
    svg_html = f"""
<div style="background-color: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 10px; padding: 10px 12px; margin-top: 4px;">
    <svg viewBox="0 0 {w} {h}" style="width: 100%; height: 135px; display: block;">
        <line x1="{pad_x}" y1="{pad_y}" x2="{w - pad_x}" y2="{pad_y}" stroke="{grid_col}" stroke-dasharray="3,3" stroke-width="1" />
        <line x1="{pad_x}" y1="{mid_y:.1f}" x2="{w - pad_x}" y2="{mid_y:.1f}" stroke="{grid_col}" stroke-width="1.2" />
        <line x1="{pad_x}" y1="{h - pad_y}" x2="{w - pad_x}" y2="{h - pad_y}" stroke="{grid_col}" stroke-dasharray="3,3" stroke-width="1" />
        <polyline fill="none" stroke="{line_col}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="{polyline_pts}" />
        {"".join(circles)}
    </svg>
    <div style="display: flex; justify-content: space-between; font-size: 0.74rem; color: {t['text_muted']}; margin-top: 2px;">
        <span>Oldest ({vals[0]:+.2f})</span>
        <span>Baseline 0.00</span>
        <span>Latest ({vals[-1]:+.2f})</span>
    </div>
</div>
"""
    _render_html(svg_html)


def render() -> None:
    if not _require_auth():
        return

    t = get_current_theme()
    user = st.session_state.user or {}
    user_name = user.get("name", "there")
    token = st.session_state.token

    # 1. Fetch History Items
    resp_history = api_client.get_history(token, limit=50)
    history_items = []
    total_count = 0
    if resp_history.get("status_code") == 200:
        h_data = resp_history.get("data", {})
        history_items = h_data.get("items", [])
        total_count = h_data.get("total", len(history_items))

    # 2. Fetch Recommendation Analytics, Habits & Trend Insights
    resp_analytics = api_client.get_recommendation_analytics(token)
    analytics_data = resp_analytics.get("data", {}) if resp_analytics.get("status_code") == 200 else {}
    accepted_count = analytics_data.get("accepted_count", 0)
    rejected_count = analytics_data.get("rejected_count", 0)
    total_decided = analytics_data.get("total_decided", 0)
    acceptance_rate = analytics_data.get("acceptance_rate", 0.0)
    target_met = analytics_data.get("target_met", False)
    target_thresh = analytics_data.get("target_threshold", 80.0)

    resp_habits = api_client.get_user_habits(token)
    accepted_habits = resp_habits.get("data", {}).get("habits", []) if resp_habits.get("status_code") == 200 else []

    resp_trends = api_client.get_trend_insights(token)
    trend_data = resp_trends.get("data", {}) if resp_trends.get("status_code") == 200 else {}

    # Header & Export
    wcol1, wcol2 = st.columns([3.5, 1.2], vertical_alignment="center")
    with wcol1:
        _render_html(
            f"""
<div class="welcome-card">
    <h2 style="margin: 0; color: {t['heading_color']};">Welcome back, {user_name}</h2>
    <p style="margin: 6px 0 0 0; color: {t['text_secondary']}; font-size: 0.98rem;">
        Your personal emotional tone, wellness habits & recommendation analytics dashboard.
    </p>
</div>
"""
        )
    with wcol2:
        pdf_bytes = build_summary_pdf(
            history_items,
            user_name=user_name,
            title="MoodMentor Personal Wellness Summary",
            analytics=analytics_data,
            habits=accepted_habits,
        )
        st.download_button(
            "📄 Download PDF Report",
            data=pdf_bytes,
            file_name="moodmentor_wellness_summary.pdf",
            mime="application/pdf",
            key="dash_dl_pdf",
            use_container_width=True,
        )

    # Timeframe filter + Calculate Top Detected Tone
    dash_tf = st.radio(
        "Dashboard Timeframe",
        options=["7 Days", "30 Days", "All Time"],
        index=2,
        horizontal=True,
        key="dash_timeframe",
    )
    scoped_items = _filter_by_timeframe(history_items, dash_tf)

    top_emotion = "—"
    emotion_counts: Counter = Counter()
    if scoped_items:
        for item in scoped_items:
            e = item.get("dominant_emotion", "").lower()
            if e == "love":
                e = "joy"
            if e:
                emotion_counts[e] += 1
        if emotion_counts:
            top_emotion = format_emotion_display(emotion_counts.most_common(1)[0][0])

    # Metric Row (4 columns)
    mcol1, mcol2, mcol3, mcol4 = st.columns(4)
    with mcol1:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Total Analyses ({dash_tf})</div>
    <div class="stat-value">{len(scoped_items) if dash_tf != 'All Time' else total_count}</div>
</div>
"""
        )
    with mcol2:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Top Detected Tone</div>
    <div class="stat-value" style="color: #2d6a4f;">{top_emotion}</div>
</div>
"""
        )
    with mcol3:
        rate_color = "#2d6a4f" if target_met else t["heading_color"]
        target_note = f"✓ Target met (≥{target_thresh:.0f}%)" if target_met else f"Target: ≥{target_thresh:.0f}% relevance"
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Habit Alignment</div>
    <div class="stat-value" style="color: {rate_color};">{acceptance_rate:.1f}%</div>
    <div style="font-size: 0.75rem; color: {t['text_muted']}; margin-top: 2px;">{target_note}</div>
</div>
"""
        )
    with mcol4:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Practices Tried</div>
    <div class="stat-value">{accepted_count} <span style="font-size: 0.95rem; font-weight: 500; color: {t['text_muted']};">/ {total_decided}</span></div>
    <div style="font-size: 0.75rem; color: #2d6a4f; margin-top: 2px;">{accepted_count} accepted • {rejected_count} passed</div>
</div>
"""
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # ── Emotional Trends & Recent Reflections ─────────────────────────────────
    trend_col, recent_col = st.columns([1, 1.2])

    with trend_col:
        st.markdown(f"### Emotional Tone Distribution ({dash_tf})")
        st.caption("Proportion of reflections classified into canonical tones:")
        if not scoped_items:
            st.info("No reflection history available in this timeframe yet.")
        else:
            total_emos = sum(emotion_counts.values()) or 1
            for emo in ["joy", "neutral", "sadness", "anger", "fear", "surprise"]:
                cnt = emotion_counts.get(emo, 0)
                pct = int((cnt / total_emos) * 100)
                theme = t["emo_themes"].get(emo, {"fill": "#4a2545", "track": "#ede7f1", "border": "#dfd3e7"})
                label = format_emotion_display(emo)
                _render_html(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 3px; font-size: 0.88rem;">
        <span style="font-weight: 600; color: {t['text_primary']};">{label}</span>
        <span style="font-weight: 700; color: {theme['fill']};">{cnt} ({pct}%)</span>
    </div>
    <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 5px; height: 8px; width: 100%; overflow: hidden;">
        <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 5px;"></div>
    </div>
</div>
"""
                )

            if len(scoped_items) >= 2:
                st.markdown("#### Polarity Trend Over Recent Entries")
                chronological = list(reversed(scoped_items[:20]))
                chart_vals = [float(item.get("compound_score", 0.0)) for item in chronological]
                _render_polarity_sparkline(chart_vals, t)

    with recent_col:
        c1, c2 = st.columns([2, 1.2], vertical_alignment="center")
        with c1:
            st.markdown("### Recent Reflections")
        with c2:
            if st.button("✨ New Analysis", key="btn_dash_new_analysis", use_container_width=True):
                st.session_state.page = "analysis"
                st.rerun()

        if not history_items:
            _render_html(
                f"""
<div class="empty-card">
    <h4 style="margin: 0; color: {t['title_color']};">No analysis records yet</h4>
    <p style="margin: 8px 0 16px 0; color: {t['text_muted']}; font-size: 0.95rem;">
        Reflect on your written messages, journals, or feedback to uncover emotional nuances and trends.
    </p>
</div>
"""
            )
            if st.button("Start your first analysis", key="btn_empty_start"):
                st.session_state.page = "analysis"
                st.rerun()
        else:
            for item in history_items[:4]:
                dom_raw = item.get("dominant_emotion", "neutral")
                dom_display = format_emotion_display(dom_raw)
                pill_key = "calm" if dom_raw.lower() == "neutral" else ("joy" if dom_raw.lower() == "love" else dom_raw.lower())
                created = item.get("created_at", "")[:16].replace("T", " ")
                text_preview = item.get("original_text", "")[:110] + (
                    "…" if len(item.get("original_text", "")) > 110 else ""
                )
                source = item.get("source_type", "text").capitalize()

                _render_html(
                    f"""
<div class="history-item-card">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <span class="emotion-pill emotion-{pill_key}">{dom_display}</span>
        <span style="font-size: 0.8rem; color: {t['text_muted']};">{created} • {source}</span>
    </div>
    <div style="color: {t['text_primary']}; font-size: 0.92rem; line-height: 1.4;">
        "{text_preview}"
    </div>
</div>
"""
                )

            if st.button("View full analysis history →", key="btn_dash_view_history"):
                st.session_state.page = "history"
                st.rerun()

    # ── Trend-Linked Proactive Wellness Insights ──────────────────────────────
    if trend_data.get("trend_detected") and trend_data.get("suggestions"):
        st.markdown("<hr style='margin: 1.5rem 0 1rem 0;'>", unsafe_allow_html=True)
        st.markdown("### 🔍 Trend-Linked Wellness Insights")
        st.caption(trend_data.get("summary", ""))
        tcols = st.columns(len(trend_data["suggestions"]))
        for tcol, sug in zip(tcols, trend_data["suggestions"]):
            with tcol:
                _render_html(
                    f"""
<div class="recommendation-card" style="margin-bottom: 0.75rem;">
    <span class="rec-category-badge">{sug.get('category', 'Wellness')}</span>
    <div style="font-size: 1.0rem; font-weight: 700; color: {t['title_color']}; margin: 6px 0 4px 0;">{sug.get('title', '')}</div>
    <div style="color: {t['desc_color']}; font-size: 0.88rem; line-height: 1.45; margin-bottom: 6px;">{sug.get('description', '')}</div>
    <div class="action-callout" style="margin: 0.35rem 0 0 0;"><strong>👉 Action:</strong> {sug.get('action_step', '')}</div>
</div>
"""
                )

    # ── My Mindful Habits & Active Practices ──────────────────────────────────
    st.markdown("<hr style='margin: 1.75rem 0 1.25rem 0;'>", unsafe_allow_html=True)

    h_col1, h_col2 = st.columns([2, 1], vertical_alignment="center")
    with h_col1:
        st.markdown("### 🌱 My Mindful Habits & Active Practices")
        st.caption("Evidence-based micro-actions you've accepted from your reflection analyses.")
    with h_col2:
        if accepted_habits:
            st.markdown(
                f"<div style='text-align: right;'><span class='status-badge-accepted'>✓ {len(accepted_habits)} Active Practice{'s' if len(accepted_habits) != 1 else ''}</span></div>",
                unsafe_allow_html=True,
            )

    if not accepted_habits:
        _render_html(
            f"""
<div class="empty-card">
    <h4 style="margin: 0; color: {t['title_color']};">No habits added yet</h4>
    <p style="margin: 8px 0 14px 0; color: {t['text_muted']}; font-size: 0.92rem;">
        When you analyze reflections in the Analysis tab, click <strong>"✓ I'll try this"</strong> on any wellness suggestion to save it here in your daily habits toolkit.
    </p>
</div>
"""
        )
        if st.button("Discover habits in Analysis →", key="btn_habits_to_analysis"):
            st.session_state.page = "analysis"
            st.rerun()
    else:
        grid_cols = st.columns(2)
        for h_idx, habit in enumerate(accepted_habits):
            with grid_cols[h_idx % 2]:
                h_id = habit.get("id")
                h_title = habit.get("title", "Mindful Practice")
                h_cat = habit.get("category", "Wellness")
                h_action = habit.get("action_step", "")
                h_desc = habit.get("description", "")
                h_date = (habit.get("accepted_at") or "")[:10]
                date_str = f"Added {h_date}" if h_date else "Active Practice"

                _render_html(
                    f"""
<div class="recommendation-card" style="margin-bottom: 0.5rem;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <span class="rec-category-badge">{h_cat}</span>
        <span style="font-size: 0.78rem; color: {t['text_muted']};">{date_str}</span>
    </div>
    <div style="font-size: 1.05rem; font-weight: 700; color: {t['title_color']}; margin-bottom: 4px;">{h_title}</div>
    <div style="color: {t['desc_color']}; font-size: 0.90rem; line-height: 1.45; margin-bottom: 8px;">{h_desc}</div>
    <div class="action-callout" style="margin: 0.5rem 0 0 0;">
        <strong>👉 Daily Action Step:</strong> {h_action}
    </div>
</div>
"""
                )
                if h_id:
                    if st.button("Remove habit", key=f"btn_remove_habit_{h_id}"):
                        d_resp = api_client.delete_recommendation(token, h_id)
                        if d_resp.get("status_code") == 200:
                            st.toast("Habit removed from active list.")
                            st.rerun()

    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "💬 **MoodMentor Wellness Note:** Emotion classification is an AI-assisted tool designed for self-reflection "
        "and general workplace wellness. It does not provide medical diagnoses or psychological assessments."
    )
