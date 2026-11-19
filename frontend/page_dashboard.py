"""
page_dashboard.py – Authenticated post-login wellness dashboard for Milestone 3.
"""

from collections import Counter
import streamlit as st
from frontend import api_client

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


def render() -> None:
    if not _require_auth():
        return

    user = st.session_state.user or {}
    user_name = user.get("name", "there")

    # Header & Welcome
    st.markdown(
        f"""
<div class="welcome-card">
    <h2 style="margin: 0; color: #4a2545;">Welcome back, {user_name}</h2>
    <p style="margin: 6px 0 0 0; color: #5a5f73; font-size: 0.98rem;">
        Your personal emotional tone, wellness habits & recommendation analytics dashboard.
    </p>
</div>
""",
        unsafe_allow_html=True,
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

    # 2. Fetch Recommendation Analytics (Milestone 3)
    resp_analytics = api_client.get_recommendation_analytics(token)
    analytics_data = resp_analytics.get("data", {}) if resp_analytics.get("status_code") == 200 else {}
    accepted_count = analytics_data.get("accepted_count", 0)
    rejected_count = analytics_data.get("rejected_count", 0)
    total_decided = analytics_data.get("total_decided", 0)
    acceptance_rate = analytics_data.get("acceptance_rate", 0.0)
    target_met = analytics_data.get("target_met", False)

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
        st.markdown(
            f"""
<div class="stat-card">
    <div class="stat-title">Total Analyses</div>
    <div class="stat-value">{total_count}</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with mcol2:
        st.markdown(
            f"""
<div class="stat-card">
    <div class="stat-title">Top Detected Tone</div>
    <div class="stat-value" style="color: #2d6a4f;">{top_emotion}</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with mcol3:
        rate_color = "#2d6a4f" if target_met else ("#4a2545" if total_decided == 0 else "#c06c84")
        st.markdown(
            f"""
<div class="stat-card">
    <div class="stat-title">Suggestion Acceptance</div>
    <div class="stat-value" style="color: {rate_color};">{acceptance_rate:.1f}%</div>
    <div style="font-size: 0.75rem; color: #6b7280; margin-top: 2px;">Target: ≥ 75.0%</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with mcol4:
        st.markdown(
            f"""
<div class="stat-card">
    <div class="stat-title">Decided Actions</div>
    <div class="stat-value">{accepted_count} <span style="font-size: 0.95rem; font-weight: 500; color: #6b7280;">/ {total_decided}</span></div>
    <div style="font-size: 0.75rem; color: #2d6a4f; margin-top: 2px;">{accepted_count} accepted • {rejected_count} passed</div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # ── Milestone 3 Target Evaluation Banner ──────────────────────────────────
    target_badge_html = (
        """
        <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 9999px; background: #eef7ed; border: 1px solid #c7e9c0; color: #2d6a4f; font-weight: 700; font-size: 0.85rem;">
            🎯 Target Met (≥ 75% Acceptance Rate)
        </div>
        """
        if target_met
        else f"""
        <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 9999px; background: #fdf5e6; border: 1px solid #fed7aa; color: #b45309; font-weight: 700; font-size: 0.85rem;">
            📈 Progressing toward 75% Pilot Target ({acceptance_rate:.1f}% / 75.0%)
        </div>
        """
    )

    st.markdown(
        f"""
<div style="background: #ffffff; border: 1px solid #eae5ef; border-radius: 12px; padding: 1.25rem 1.4rem; margin-bottom: 1.5rem; box-shadow: 0 1px 3px rgba(74, 37, 69, 0.03);">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <h4 style="margin: 0; color: #4a2545;">Wellness Suggestion Acceptance (Milestone 3 Pilot)</h4>
        {target_badge_html}
    </div>
    <p style="margin: 0 0 12px 0; color: #5a5f73; font-size: 0.92rem; line-height: 1.45;">
        Tracking user alignment with AI-recommended micro-interventions. A higher acceptance rate indicates 
        well-calibrated suggestions suited to your emotional reflections.
    </p>
    <div style="background: #ede7f1; border-radius: 6px; height: 10px; width: 100%; overflow: hidden;">
        <div style="background: {'#2d6a4f' if target_met else '#c06c84'}; width: {min(100, int(acceptance_rate))}%; height: 100%; border-radius: 6px;"></div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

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
                theme = _EMO_THEMES.get(emo, {"fill": "#4a2545", "track": "#ede7f1", "border": "#dfd3e7"})
                st.markdown(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 3px; font-size: 0.88rem;">
        <span style="font-weight: 600; color: #2b2d42;">{emo.capitalize()}</span>
        <span style="font-weight: 700; color: {theme['fill']};">{cnt} ({pct}%)</span>
    </div>
    <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 5px; height: 8px; width: 100%; overflow: hidden;">
        <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 5px;"></div>
    </div>
</div>
""",
                    unsafe_allow_html=True,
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
            st.markdown(
                """
<div class="empty-card">
    <h4 style="margin: 0; color: #4a2545;">No analysis records yet</h4>
    <p style="margin: 8px 0 16px 0; color: #6b7280; font-size: 0.95rem;">
        Reflect on your written messages, journals, or feedback to uncover emotional nuances and trends.
    </p>
</div>
""",
                unsafe_allow_html=True,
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

                st.markdown(
                    f"""
<div class="history-item-card">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <span class="emotion-pill emotion-{dom.lower()}">{dom}</span>
        <span style="font-size: 0.8rem; color: #8c8fa1;">{created} • {source}</span>
    </div>
    <div style="color: #2d3142; font-size: 0.92rem; line-height: 1.4;">
        "{text_preview}"
    </div>
</div>
""",
                    unsafe_allow_html=True,
                )

            if st.button("View full analysis history →", key="btn_dash_view_history"):
                st.session_state.page = "history"
                st.rerun()

    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "💬 **MoodMentor Wellness Note:** Emotion classification is an AI-assisted tool designed for self-reflection "
        "and general workplace wellness. It does not provide medical diagnoses or psychological assessments."
    )
