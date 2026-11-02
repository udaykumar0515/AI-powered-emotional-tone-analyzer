"""
page_analysis.py – Text input and file upload emotion analysis page for Milestone 2.
"""

import csv
import io
from datetime import datetime, timezone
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
        st.warning("Please log in to use the emotion analysis tool.")
        if st.button("Go to login", key="analysis_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_emotion_bars(emotions: dict) -> None:
    html_parts = []
    for emo, score in emotions.items():
        if emo.lower() == "love":
            continue
        theme = _EMO_THEMES.get(
            emo.lower(), {"fill": "#2d6a4f", "track": "#eef7ed", "border": "#c7e9c0"}
        )
        pct = max(0, min(100, int(score * 100)))
        html_parts.append(
            f"""
        <div style="margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-size: 0.88rem;">
                <span style="font-weight: 600; color: #2b2d42;">{emo.capitalize()}</span>
                <span style="font-weight: 700; color: {theme['fill']};">{pct}%</span>
            </div>
            <div style="background-color: {theme['track']}; border: 1px solid {theme['border']}; border-radius: 6px; height: 10px; width: 100%; overflow: hidden;">
                <div style="background-color: {theme['fill']}; width: {pct}%; height: 100%; border-radius: 6px; transition: width 0.3s ease;"></div>
            </div>
        </div>
        """
        )
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def _render_baseline_card(
    label: str, compound: float, pos: float, neg: float, neu: float
) -> None:
    pill_cls = f"sentiment-{label.lower()}"
    comp_color = (
        "#2d6a4f"
        if compound >= 0.05
        else ("#b91c1c" if compound <= -0.05 else "#4a2545")
    )
    html = f"""
    <div class="baseline-card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
            <span style="font-size: 0.82rem; font-weight: 600; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em;">VADER Polarity</span>
            <span class="sentiment-pill {pill_cls}">{label}</span>
        </div>
        <div style="background-color: #faf8f5; border: 1px solid #ebe5df; border-radius: 8px; padding: 14px 10px; text-align: center; margin-bottom: 12px;">
            <div style="font-size: 0.78rem; font-weight: 600; text-transform: uppercase; color: #6b7280; letter-spacing: 0.05em;">Compound Score</div>
            <div style="font-size: 2.1rem; font-weight: 800; color: {comp_color}; margin: 2px 0;">{compound:+.4f}</div>
            <div style="font-size: 0.75rem; color: #8c8fa1;">Range: -1.0 (most negative) to +1.0 (most positive)</div>
        </div>
        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; text-align: center;">
            <div style="background-color: #f7faf8; border: 1px solid #e1ebe3; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: #6b7280; text-transform: uppercase;">Positive</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #2d6a4f; margin-top: 2px;">{pos:.2f}</div>
            </div>
            <div style="background-color: #fdf7f7; border: 1px solid #fae3e3; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: #6b7280; text-transform: uppercase;">Negative</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #b91c1c; margin-top: 2px;">{neg:.2f}</div>
            </div>
            <div style="background-color: #f8f9fa; border: 1px solid #e9ecef; border-radius: 6px; padding: 8px 4px;">
                <div style="font-size: 0.72rem; font-weight: 600; color: #6b7280; text-transform: uppercase;">Neutral</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #4b5563; margin-top: 2px;">{neu:.2f}</div>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def _render_results(data: dict) -> None:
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
                st.markdown(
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
""",
                    unsafe_allow_html=True,
                )

            st.markdown(
                f"""
<div style="display: flex; gap: 12px; align-items: center; margin-bottom: 8px;">
    <span style="font-size: 0.88rem; color: #6b7280; font-weight: 600;">Dominant Tone:</span>
    <span class="emotion-pill emotion-{dom.lower()}">{dom}</span>
    <span style="font-size: 0.88rem; color: #6b7280; font-weight: 600; margin-left: 12px;">Baseline Polarity:</span>
    <span class="sentiment-pill sentiment-{label.lower()}">{label}</span>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
<div class="quote-card">
    "{r['original_text'][:500] + ('…' if len(r['original_text']) > 500 else '')}"
</div>
""",
                unsafe_allow_html=True,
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
                st.markdown(
                    f"<div style='font-size: 0.82rem; color: #4a2545; margin-top: 8px;'>"
                    f"✓ Saved to your Analysis History (ID: #{history_id})</div>",
                    unsafe_allow_html=True,
                )

            st.caption(
                "ℹ️ **Responsible AI Notice:** Scores reflect statistical model predictions for wellness reflection, "
                "not psychological diagnoses."
            )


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
                    _render_results(resp.get("data", {}))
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
                    _render_results(resp["data"])
                elif resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = resp["data"].get("detail", "File analysis failed.")
                    st.error(detail)
