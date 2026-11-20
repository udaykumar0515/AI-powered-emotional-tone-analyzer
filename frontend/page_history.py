"""
page_history.py – Dedicated persistent analysis history page for Milestone 2.
"""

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
        st.warning("Please log in to view your analysis history.")
        if st.button("Go to login", key="hist_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_emotion_bars(emotions: dict) -> None:
    t = get_current_theme()
    emo_themes = t["emo_themes"]
    html_parts = []
    for emo, score in emotions.items():
        if emo.lower() == "love":
            continue
        theme = emo_themes.get(
            emo.lower(), {"fill": "#2d6a4f", "track": "#eef7ed", "border": "#c7e9c0"}
        )
        pct = max(0, min(100, int(score * 100)))
        html_parts.append(
            f"""
        <div style="margin-bottom: 10px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px; font-size: 0.85rem;">
                <span style="font-weight: 600; color: {t['text_primary']};">{emo.capitalize()}</span>
                <span style="font-weight: 700; color: {theme['fill']};">{pct}%</span>
            </div>
            <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 6px; height: 9px; width: 100%; overflow: hidden;">
                <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 6px;"></div>
            </div>
        </div>
        """
        )
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def _render_baseline_card(label: str, compound: float) -> None:
    t = get_current_theme()
    pill_cls = f"sentiment-{label.lower()}"
    comp_color = (
        t["comp_pos"]
        if compound >= 0.05
        else (t["comp_neg"] if compound <= -0.05 else t["comp_neu"])
    )
    html = f"""
    <div class="baseline-card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
            <span style="font-size: 0.82rem; font-weight: 600; color: {t['text_secondary']}; text-transform: uppercase; letter-spacing: 0.05em;">VADER Polarity</span>
            <span class="sentiment-pill {pill_cls}">{label}</span>
        </div>
        <div style="background-color: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 8px; padding: 14px 10px; text-align: center;">
            <div style="font-size: 0.78rem; font-weight: 600; text-transform: uppercase; color: {t['text_muted']}; letter-spacing: 0.05em;">Compound Score</div>
            <div style="font-size: 1.85rem; font-weight: 800; color: {comp_color}; margin-top: 2px;">{compound:+.4f}</div>
            <div style="font-size: 0.76rem; color: {t['text_muted']}; margin-top: 2px;">Scale: -1.0 to +1.0</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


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

    if resp.get("status_code") == 401:
        st.error("Session expired. Please log in again.")
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
        return

    if resp.get("status_code") != 200:
        st.error(resp.get("error", "Could not load your history. Please check your backend connection."))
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

    st.markdown(f"**Total Saved Records:** `{total}`")
    st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

    for item in items:
        rec_id = item["id"]
        dom_raw = item.get("dominant_emotion", "neutral")
        if dom_raw.lower() == "love":
            dom_raw = "joy"
        dom = dom_raw.capitalize()
        label = item.get("sentiment_label", "Neutral")
        created = item.get("created_at", "")[:16].replace("T", " ")
        source = item.get("source_type", "text").capitalize()
        scores = item.get("emotion_scores", {})
        compound = item.get("compound_score", 0.0)
        text = item.get("original_text", "")

        card_title = f"{created}  |  Dominant: {dom}  |  VADER: {label} ({compound:+.2f})"

        with st.expander(card_title, expanded=False):
            st.markdown(f"**Input Source:** `{source}`  •  **Record ID:** `#{rec_id}`")
            st.markdown(
                f"""
<div class="quote-card" style="margin-top: 6px;">
    "{text}"
</div>
""",
                unsafe_allow_html=True,
            )

            col1, col2 = st.columns([1.1, 0.9])
            with col1:
                st.markdown("#### Transformer Emotion Breakdown")
                st.markdown(
                    f"**Dominant:** <span class='emotion-pill emotion-{dom.lower()}'>{dom}</span>",
                    unsafe_allow_html=True,
                )
                st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
                if scores:
                    _render_emotion_bars(scores)

            with col2:
                st.markdown("#### Baseline Sentiment")
                _render_baseline_card(label=label, compound=compound)

            st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
            if st.button(f"🗑️ Delete Record #{rec_id}", key=f"del_{rec_id}"):
                del_resp = api_client.delete_history_item(token, rec_id)
                if del_resp["status_code"] == 200:
                    st.success(f"Record #{rec_id} deleted.")
                    st.rerun()
                else:
                    st.error("Could not delete record.")
