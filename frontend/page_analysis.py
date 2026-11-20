"""
page_analysis.py – Text input and file upload emotion analysis page for Milestone 2.
"""

import csv
import io
from datetime import datetime, timezone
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
        st.warning("Please log in to use the emotion analysis tool.")
        if st.button("Go to login", key="analysis_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_html(html: str) -> None:
    """Render HTML safely without triggering Markdown indented code block parsing."""
    cleaned = "\n".join(line.strip() for line in html.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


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
<div style="margin-bottom: 12px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-size: 0.88rem;">
        <span style="font-weight: 600; color: {t['text_primary']};">{emo.capitalize()}</span>
        <span style="font-weight: 700; color: {theme['fill']};">{pct}%</span>
    </div>
    <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 6px; height: 10px; width: 100%; overflow: hidden;">
        <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 6px; transition: width 0.3s ease;"></div>
    </div>
</div>
"""
        )
    _render_html("".join(html_parts))


def _render_baseline_card(
    label: str, compound: float, pos: float, neg: float, neu: float
) -> None:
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
        <div style="background-color: {t['box_bg']}; border: 1px solid {t['box_border']}; border-radius: 8px; padding: 14px 10px; text-align: center; margin-bottom: 12px;">
            <div style="font-size: 0.78rem; font-weight: 600; text-transform: uppercase; color: {t['text_muted']}; letter-spacing: 0.05em;">Compound Score</div>
            <div style="font-size: 2.1rem; font-weight: 800; color: {comp_color}; margin: 2px 0;">{compound:+.4f}</div>
            <div style="font-size: 0.75rem; color: {t['text_muted']};">Range: -1.0 (most negative) to +1.0 (most positive)</div>
        </div>
        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; text-align: center;">
            <div style="background-color: {t['pos_bg']}; border: 1px solid {t['pos_border']}; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: {t['text_muted']}; text-transform: uppercase;">Positive</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: {t['pos_text']}; margin-top: 2px;">{pos:.2f}</div>
            </div>
            <div style="background-color: {t['neg_bg']}; border: 1px solid {t['neg_border']}; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: {t['text_muted']}; text-transform: uppercase;">Negative</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: {t['neg_text']}; margin-top: 2px;">{neg:.2f}</div>
            </div>
            <div style="background-color: {t['neu_bg']}; border: 1px solid {t['neu_border']}; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: {t['text_muted']}; text-transform: uppercase;">Neutral</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: {t['neu_text']}; margin-top: 2px;">{neu:.2f}</div>
            </div>
        </div>
    </div>
    """
    _render_html(html)


def _render_results(data: dict) -> None:
    t = get_current_theme()
    results = data.get("results", [])
    summary = data.get("summary", {})

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)
    st.markdown("### Analysis Results")

    # High-level summary metrics
    scol1, scol2, scol3, scol4 = st.columns(4)
    with scol1:
        st.metric("Total Processed", len(results))
    with scol2:
        st.metric("Positive (VADER)", summary.get("Positive", 0))
    with scol3:
        st.metric("Negative (VADER)", summary.get("Negative", 0))
    with scol4:
        st.metric("Neutral (VADER)", summary.get("Neutral", 0))

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Detailed item results
    for idx, r in enumerate(results, start=1):
        dom = r.get("dominant_emotion", "neutral")
        if dom.lower() == "love":
            dom = "joy"
        dom = dom.capitalize()
        label = r.get("sentiment_label", "Neutral")
        compound = float(r.get("compound_score", 0.0))
        emotions = r.get("emotions", {})
        history_id = r.get("saved_history_id")
        crisis = r.get("crisis_flag", False)

        with st.container():
            st.markdown(f"#### Reflection #{idx}")

            if crisis:
                _render_html(
                    """
<div class="crisis-card">
    <div style="font-size: 1.1rem; font-weight: 700; color: #7f1d1d; margin-bottom: 6px;">
        ⚠️ Responsible AI Support Notice
    </div>
    <div style="color: #991b1b; font-size: 0.95rem; line-height: 1.45;">
        Your text suggests significant distress. MoodMentor is an AI self-reflection companion and cannot substitute professional human care. 
        If you or someone you know is struggling or in crisis, help is available. 
        Reach out to a trusted counselor, employee wellness contact, or crisis support lifeline (988 in the US/Canada, or local emergency services).
    </div>
</div>
"""
                )

            _render_html(
                f"""
<div style="display: flex; gap: 12px; align-items: center; margin-bottom: 8px;">
    <span style="font-size: 0.88rem; color: {t['text_secondary']}; font-weight: 600;">Dominant Tone:</span>
    <span class="emotion-pill emotion-{dom.lower()}">{dom}</span>
    <span style="font-size: 0.88rem; color: {t['text_secondary']}; font-weight: 600; margin-left: 12px;">Baseline Polarity:</span>
    <span class="sentiment-pill sentiment-{label.lower()}">{label}</span>
</div>
"""
            )

            _render_html(
                f"""
<div class="quote-card">
    "{r['original_text'][:500] + ('…' if len(r['original_text']) > 500 else '')}"
</div>
"""
            )

            col_emotion, col_baseline = st.columns([1.2, 0.8])

            with col_emotion:
                st.markdown("#### Emotion Category Confidences")
                st.caption("Continuous model confidence scores [0.0, 1.0] across canonical categories:")
                if emotions:
                    _render_emotion_bars(emotions)

            with col_baseline:
                st.markdown("#### Baseline Comparison")
                st.caption("Retained VADER rule-based polarity baseline:")
                _render_baseline_card(
                    label=label,
                    compound=compound,
                    pos=float(r.get("positive_score", 0.0)),
                    neg=float(r.get("negative_score", 0.0)),
                    neu=float(r.get("neutral_score", 0.0)),
                )

            if history_id:
                _render_html(
                    f"<div style='font-size: 0.82rem; color: {t['history_id_color']}; margin-top: 8px; font-weight: 600;'>"
                    f"✓ Saved to your Analysis History (ID: #{history_id})</div>"
                )

            # Curated Wellness Suggestions with Feedback
            _render_recommendations(r, idx)

            st.caption(
                "ℹ️ **Responsible AI Notice:** Scores reflect statistical model predictions for wellness reflection, "
                "not psychological diagnoses."
            )


def _render_recommendations(result: dict, item_idx: int) -> None:
    """Render curated wellness recommendations with interactive Accept and Reject actions."""
    t = get_current_theme()
    history_id = result.get("saved_history_id")
    dom = result.get("dominant_emotion", "neutral")
    emotions = result.get("emotions", {})
    token = st.session_state.token

    st.markdown("<hr style='margin: 1.25rem 0;'>", unsafe_allow_html=True)
    st.markdown("#### 💡 Recommended Next Steps & Wellness Micro-Actions")
    st.caption(
        "Low-friction, evidence-based practices tailored to your detected tone. "
        "Your feedback helps personalize future recommendations."
    )

    cache_key = f"recs_cache_{history_id}" if history_id else f"recs_cache_{dom}_{item_idx}"

    if cache_key not in st.session_state:
        with st.spinner("Generating tailored wellness micro-actions…"):
            resp = api_client.get_recommendations(
                token=token,
                analysis_id=history_id,
                dominant_emotion=dom,
                emotions=emotions,
                limit=3,
            )
            if resp.get("status_code") == 200:
                st.session_state[cache_key] = resp.get("data", {}).get("recommendations", [])
            else:
                st.session_state[cache_key] = []

    recs = st.session_state.get(cache_key, [])
    if not recs:
        st.info("No recommendations available at this time.")
        return

    for rec in recs:
        rec_id = rec.get("id")
        title = rec.get("title", "")
        category = rec.get("category", "Wellness")
        desc = rec.get("description", "")
        action = rec.get("action_step", "")
        current_status = rec.get("status", "pending")

        badge_html = ""
        if current_status == "accepted":
            badge_html = '<span class="status-badge-accepted">✓ Accepted — Added to habits</span>'
        elif current_status == "rejected":
            badge_html = '<span class="status-badge-rejected">✕ Not for me</span>'

        card_html = f"""
<div class="recommendation-card">
<div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px;">
<span class="rec-category-badge">{category}</span>
<div>{badge_html}</div>
</div>
<div style="font-size: 1.05rem; font-weight: 700; color: {t['title_color']}; margin-bottom: 4px;">{title}</div>
<div style="color: {t['desc_color']}; font-size: 0.92rem; line-height: 1.5; margin-bottom: 8px;">{desc}</div>
<div class="action-callout"><strong>👉 Action Step:</strong> {action}</div>
</div>
"""
        _render_html(card_html)

        if current_status == "accepted":
            if st.button("🌱 View in Dashboard Habits →", key=f"btn_view_habits_{rec_id}_{item_idx}"):
                st.session_state.page = "dashboard"
                st.rerun()

        if current_status == "pending" and rec_id:
            bcol1, bcol2, _ = st.columns([1.1, 1.1, 2.8])
            with bcol1:
                if st.button("✓ I'll try this", key=f"btn_accept_{rec_id}_{item_idx}", use_container_width=True):
                    api_client.submit_recommendation_feedback(token, rec_id, "accepted")
                    rec["status"] = "accepted"
                    st.toast("Suggestion accepted! Great step toward mindful wellness.")
                    st.rerun()
            with bcol2:
                if st.button("✕ Not for me", key=f"btn_reject_{rec_id}_{item_idx}", use_container_width=True):
                    api_client.submit_recommendation_feedback(token, rec_id, "rejected")
                    rec["status"] = "rejected"
                    st.toast("Preference noted.")
                    st.rerun()


def render() -> None:
    if not _require_auth():
        return

    st.markdown("## Emotional Tone Analysis")
    st.markdown(
        "Analyze your written reflections, messages, or notes to reveal nuanced emotional tones "
        "using fine-grained transformer classification."
    )
    st.markdown("---")

    tab_text, tab_file = st.tabs(["📝 Text Entry", "📁 File Upload (.txt / .csv)"])

    # ── Tab 1: Text Entry ─────────────────────────────────────────────────────
    with tab_text:
        text_input = st.text_area(
            "Enter text for reflection",
            height=150,
            placeholder="Type or paste reflection notes, messages, or thoughts here…",
            key="analysis_text_input",
        )
        st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
        if st.button("Analyze Emotion & Tone", key="btn_run_text_analysis", use_container_width=True):
            if not text_input or not text_input.strip():
                st.error("Please enter non-empty text to analyze.")
            else:
                with st.spinner("Classifying emotional tones with DistilBERT…"):
                    try:
                        resp = api_client.analyze_text(st.session_state.token, text_input.strip())
                    except Exception:
                        st.error("Could not reach backend API. Is the server running?")
                        return

                if resp.get("status_code") == 200:
                    st.session_state["analysis_results"] = resp.get("data", {})
                    st.rerun()
                elif resp.get("status_code") == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = resp.get("data", {}).get("detail", resp.get("error", "Analysis failed."))
                    st.error(detail)

    # ── Tab 2: File Upload ────────────────────────────────────────────────────
    with tab_file:
        uploaded = st.file_uploader(
            "Upload plain text (.txt) or spreadsheet (.csv) up to 2 MB",
            type=["txt", "csv"],
            key="analysis_file_uploader",
        )

        csv_column = ""
        if uploaded and uploaded.name.lower().endswith(".csv"):
            raw = uploaded.read()
            uploaded.seek(0)
            try:
                detected_text = raw.decode("utf-8", errors="replace")
                reader = csv.DictReader(io.StringIO(detected_text))
                headers = reader.fieldnames or []
                if headers:
                    csv_column = st.selectbox(
                        "Select column containing text to analyze:",
                        options=list(headers),
                        key="csv_col_selector",
                    )
            except Exception:
                pass

        st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
        if st.button("Process Uploaded File", key="btn_run_file_analysis", use_container_width=True):
            if not uploaded:
                st.error("Please select a file to upload first.")
            else:
                uploaded.seek(0)
                file_bytes = uploaded.read()
                with st.spinner("Processing file contents…"):
                    try:
                        resp = api_client.analyze_file(
                            st.session_state.token,
                            file_bytes,
                            uploaded.name,
                            csv_column=csv_column,
                        )
                    except Exception:
                        st.error("Could not connect to backend.")
                        return

                if resp["status_code"] == 200:
                    st.session_state["analysis_results"] = resp["data"]
                    st.rerun()
                elif resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = resp["data"].get("detail", "File analysis failed.")
                    st.error(detail)

    # ── Render Persistent Results & Action Cards ──────────────────────────────
    if st.session_state.get("analysis_results"):
        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)
        rcol1, rcol2 = st.columns([4, 1.2], vertical_alignment="center")
        with rcol2:
            if st.button("🗑️ Clear Results", key="btn_clear_analysis_results", use_container_width=True):
                st.session_state.pop("analysis_results", None)
                st.rerun()
        _render_results(st.session_state["analysis_results"])
