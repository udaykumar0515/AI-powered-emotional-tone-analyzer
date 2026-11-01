"""
page_history.py – Dedicated persistent analysis history page for Milestone 2.
"""

import streamlit as st
from frontend import api_client


def _require_auth() -> bool:
    if not st.session_state.token:
        st.warning("Please log in to view your analysis history.")
        if st.button("Go to login", key="hist_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def render() -> None:
    if not _require_auth():
        return

    st.markdown("## Analysis History")
    st.markdown(
        "Review your previously analyzed texts, dominant emotion trends, and confidence breakdowns."
    )
    st.markdown("---")

    token = st.session_state.token
    resp = api_client.get_history(token, limit=50)

    if resp["status_code"] == 401:
        st.error("Session expired. Please log in again.")
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
        return

    if resp["status_code"] != 200:
        st.error("Could not load your history. Please check your backend connection.")
        return

    data = resp["data"]
    items = data.get("items", [])
    total = data.get("total", len(items))

    if not items:
        st.markdown(
            """
<div class="empty-card">
    <h3 style="margin: 0; color: #4a2545;">No saved analyses</h3>
    <p style="margin: 8px 0 16px 0; color: #6b7280; font-size: 0.95rem;">
        You haven't analyzed any text yet. Submit an entry to start tracking your reflections.
    </p>
</div>
""",
            unsafe_allow_html=True,
        )
        if st.button("Go to Text Analysis", key="hist_empty_start"):
            st.session_state.page = "analysis"
            st.rerun()
        return

    st.markdown(f"**Total Records:** `{total}`")
    st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

    for item in items:
        rec_id = item["id"]
        dom = item.get("dominant_emotion", "neutral").capitalize()
        label = item.get("sentiment_label", "Neutral")
        created = item.get("created_at", "")[:16].replace("T", " ")
        source = item.get("source_type", "text").capitalize()
        scores = item.get("emotion_scores", {})
        compound = item.get("compound_score", 0.0)
        text = item.get("original_text", "")

        card_title = f"{created}  |  Dominant: {dom}  |  VADER: {label} ({compound:+.2f})"

        with st.expander(card_title, expanded=False):
            st.markdown(f"**Input Source:** `{source}`  •  **Record ID:** `#{rec_id}`")
            st.markdown("**Original Text:**")
            st.text(text)

            col1, col2 = st.columns([1, 1])
            with col1:
                st.markdown("#### Transformer Emotion Breakdown")
                st.markdown(f"**Dominant:** <span class='emotion-pill emotion-{dom.lower()}'>{dom}</span>", unsafe_allow_html=True)
                if scores:
                    for emo, val in scores.items():
                        pct = int(val * 100)
                        st.write(f"**{emo.capitalize()}** ({pct}%)")
                        st.progress(min(1.0, max(0.0, float(val))))

            with col2:
                st.markdown("#### Baseline Sentiment")
                st.metric("Compound Score", f"{compound:+.4f}")
                st.markdown(f"**Classification:** `{label}`")

            st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
            if st.button(f"🗑️ Delete Record #{rec_id}", key=f"del_{rec_id}"):
                del_resp = api_client.delete_history_item(token, rec_id)
                if del_resp["status_code"] == 200:
                    st.success(f"Record #{rec_id} deleted.")
                    st.rerun()
                else:
                    st.error("Could not delete record.")

