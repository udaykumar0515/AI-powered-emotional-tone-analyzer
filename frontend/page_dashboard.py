"""
page_dashboard.py – Authenticated post-login wellness dashboard for Milestone 2.
"""

import streamlit as st
from collections import Counter
from datetime import datetime
from frontend import api_client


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
        Your personal emotional tone & wellness reflection dashboard.
    </p>
</div>
""",
        unsafe_allow_html=True,
    )

    # Fetch fresh history for metrics
    token = st.session_state.token
    resp = api_client.get_history(token, limit=20)
    history_items = []
    total_count = 0

    if resp.get("status_code") == 200:
        data = resp.get("data", {})
        history_items = data.get("items", [])
        total_count = data.get("total", len(history_items))

    # Metric Row
    top_emotion = "—"
    last_active = "Today"
    if history_items:
        emotions = [
            ("Joy" if item.get("dominant_emotion", "").lower() == "love" else item.get("dominant_emotion", "").capitalize())
            for item in history_items
            if item.get("dominant_emotion")
        ]
        if emotions:
            top_emotion = Counter(emotions).most_common(1)[0][0]
        first_date = history_items[0].get("created_at", "")[:10]
        if first_date:
            last_active = first_date

    mcol1, mcol2, mcol3 = st.columns(3)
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
        st.markdown(
            f"""
<div class="stat-card">
    <div class="stat-title">Last Activity</div>
    <div class="stat-value" style="font-size: 1.25rem;">{last_active}</div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # Action Banner
    c1, c2 = st.columns([2, 1], vertical_alignment="center")
    with c1:
        st.markdown("### Recent Reflections")
    with c2:
        if st.button("✨ New Text Analysis", key="btn_dash_new_analysis", use_container_width=True):
            st.session_state.page = "analysis"
            st.rerun()

    # Recent list or Empty State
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
            text_preview = item.get("original_text", "")[:120] + ("…" if len(item.get("original_text", "")) > 120 else "")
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
