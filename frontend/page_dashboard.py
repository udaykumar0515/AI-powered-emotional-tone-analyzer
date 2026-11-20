"""
page_dashboard.py – Authenticated post-login wellness dashboard for Milestone 3.
"""

from collections import Counter
import streamlit as st
from frontend import api_client
from frontend.theme import get_current_theme

_EMO_THEMES = {
    "joy": {"fill": "#2d6a4f", "track": "#eef7ed", "border": "#c7e9c0"},
    "sadness": {"fill": "#2b6cb0", "track": "#ebf3fa", "border": "#c5dbee"},
    "anger": {"fill": "#c53030", "track": "#fdf0f0", "border": "#f8c8c8"},
    "fear": {"fill": "#6b46c1", "track": "#f5eefb", "border": "#dfc6f8"},
    "surprise": {"fill": "#d69e2e", "track": "#fff8ec", "border": "#fed7aa"},
    "neutral": {"fill": "#718096", "track": "#f3f4f6", "border": "#e5e7eb"},
}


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


def render() -> None:
    if not _require_auth():
        return

    t = get_current_theme()
    user = st.session_state.user or {}
    user_name = user.get("name", "there")

    # Header & Welcome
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

    token = st.session_state.token

    # 1. Fetch History Items
    resp_history = api_client.get_history(token, limit=50)
    history_items = []
    total_count = 0
    if resp_history.get("status_code") == 200:
        h_data = resp_history.get("data", {})
        history_items = h_data.get("items", [])
        total_count = h_data.get("total", len(history_items))

    # 2. Fetch Recommendation Analytics & User Habits
    resp_analytics = api_client.get_recommendation_analytics(token)
    analytics_data = resp_analytics.get("data", {}) if resp_analytics.get("status_code") == 200 else {}
    accepted_count = analytics_data.get("accepted_count", 0)
    rejected_count = analytics_data.get("rejected_count", 0)
    total_decided = analytics_data.get("total_decided", 0)
    acceptance_rate = analytics_data.get("acceptance_rate", 0.0)
    target_met = analytics_data.get("target_met", False)

    resp_habits = api_client.get_user_habits(token)
    accepted_habits = resp_habits.get("data", {}).get("habits", []) if resp_habits.get("status_code") == 200 else []

    # Calculate Top Detected Tone
    top_emotion = "—"
    emotion_counts: Counter = Counter()
    if history_items:
        for item in history_items:
            e = item.get("dominant_emotion", "").lower()
            if e == "love":
                e = "joy"
            if e:
                emotion_counts[e] += 1
        if emotion_counts:
            top_emotion = emotion_counts.most_common(1)[0][0].capitalize()

    # Metric Row (4 columns)
    mcol1, mcol2, mcol3, mcol4 = st.columns(4)
    with mcol1:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Total Analyses</div>
    <div class="stat-value">{total_count}</div>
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
        rate_color = "#2d6a4f" if acceptance_rate >= 50.0 else "#4a2545"
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Habit Alignment</div>
    <div class="stat-value" style="color: {rate_color};">{acceptance_rate:.1f}%</div>
    <div style="font-size: 0.75rem; color: #6b7280; margin-top: 2px;">Suggestions you accepted</div>
</div>
"""
        )
    with mcol4:
        _render_html(
            f"""
<div class="stat-card">
    <div class="stat-title">Practices Tried</div>
    <div class="stat-value">{accepted_count} <span style="font-size: 0.95rem; font-weight: 500; color: #6b7280;">/ {total_decided}</span></div>
    <div style="font-size: 0.75rem; color: #2d6a4f; margin-top: 2px;">{accepted_count} accepted • {rejected_count} passed</div>
</div>
"""
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # ── Emotional Trends & Recent Reflections ─────────────────────────────────
    trend_col, recent_col = st.columns([1, 1.2])

    with trend_col:
        st.markdown("### Emotional Tone Distribution")
        st.caption("Proportion of reflections classified into canonical tones:")
        if not history_items:
            st.info("No reflection history available yet.")
        else:
            total_emos = sum(emotion_counts.values()) or 1
            for emo in ["joy", "neutral", "sadness", "anger", "fear", "surprise"]:
                cnt = emotion_counts.get(emo, 0)
                pct = int((cnt / total_emos) * 100)
                theme = t["emo_themes"].get(emo, {"fill": "#4a2545", "track": "#ede7f1", "border": "#dfd3e7"})
                _render_html(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 3px; font-size: 0.88rem;">
        <span style="font-weight: 600; color: {t['text_primary']};">{emo.capitalize()}</span>
        <span style="font-weight: 700; color: {theme['fill']};">{cnt} ({pct}%)</span>
    </div>
    <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 5px; height: 8px; width: 100%; overflow: hidden;">
        <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 5px;"></div>
    </div>
</div>
"""
                )

    with recent_col:
        # Action Banner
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
                if dom_raw.lower() == "love":
                    dom_raw = "joy"
                dom = dom_raw.capitalize()
                created = item.get("created_at", "")[:16].replace("T", " ")
                text_preview = item.get("original_text", "")[:110] + (
                    "…" if len(item.get("original_text", "")) > 110 else ""
                )
                source = item.get("source_type", "text").capitalize()

                _render_html(
                    f"""
<div class="history-item-card">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <span class="emotion-pill emotion-{dom.lower()}">{dom}</span>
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
                h_title = habit.get("title", "Mindful Practice")
                h_cat = habit.get("category", "Wellness")
                h_action = habit.get("action_step", "")
                h_desc = habit.get("description", "")
                h_date = habit.get("accepted_at", "")[:10]
                date_str = f"Added {h_date}" if h_date else "Active Practice"

                _render_html(
                    f"""
<div class="recommendation-card" style="margin-bottom: 1rem;">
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

    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "💬 **MoodMentor Wellness Note:** Emotion classification is an AI-assisted tool designed for self-reflection "
        "and general workplace wellness. It does not provide medical diagnoses or psychological assessments."
    )
