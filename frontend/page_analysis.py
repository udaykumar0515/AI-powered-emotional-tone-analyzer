"""
page_analysis.py – Text input and file upload sentiment analysis page.
"""

import csv
import io
import streamlit as st
from frontend import api_client


def _require_auth() -> bool:
    if not st.session_state.token:
        st.warning("Please log in to use the analysis tool.")
        if st.button("Go to login", key="analysis_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_results(data: dict) -> None:
    """Display sentiment results, deep emotion classification, and summary."""
    results = data.get("results", [])
    summary = data.get("summary", {})

    if len(results) > 1:
        st.markdown("### Batch Summary")
        cols = st.columns(3)
        cols[0].metric("Positive Sentiment", summary.get("Positive", 0))
        cols[1].metric("Negative Sentiment", summary.get("Negative", 0))
        cols[2].metric("Neutral Sentiment", summary.get("Neutral", 0))
        st.markdown("---")

    st.markdown("### Analysis Results")
    for i, r in enumerate(results, 1):
        prefix = f"**Item {i}**  " if len(results) > 1 else ""
        label = r.get("sentiment_label", "Neutral")
        compound = r.get("compound_score", 0.0)
        dominant = r.get("dominant_emotion", "neutral").capitalize()
        crisis = r.get("crisis_flag", False)

        header_title = f"{prefix}[ {label} | Dominant: {dominant} ]  compound: {compound:+.4f}"

        with st.expander(header_title, expanded=(len(results) == 1)):
            if crisis:
                st.error(
                    "⚠️ Safety Alert: The text contains indicators of severe emotional distress. "
                    "If you or someone you know needs help, please contact a professional counselor "
                    "or a dedicated crisis helpline immediately."
                )

            st.markdown("**Original Text:**")
            st.text(r["original_text"][:500] + ("…" if len(r["original_text"]) > 500 else ""))

            col_baseline, col_emotion = st.columns([1, 1])

            with col_baseline:
                st.markdown("#### 1. VADER Baseline")
                st.markdown(f"**Polarity:** `{label}`")
                st.metric("Compound Score", f"{compound:+.4f}")
                bcols = st.columns(3)
                bcols[0].metric("Pos", f"{r.get('positive_score', 0.0):.3f}")
                bcols[1].metric("Neg", f"{r.get('negative_score', 0.0):.3f}")
                bcols[2].metric("Neu", f"{r.get('neutral_score', 0.0):.3f}")

            with col_emotion:
                st.markdown("#### 2. Deep Emotion Model (DistilBERT)")
                st.markdown(f"**Dominant Emotion:** `{dominant}`")
                emotions = r.get("emotions", {})
                if emotions:
                    for emo, score in emotions.items():
                        pct = int(score * 100)
                        st.write(f"**{emo.capitalize()}** ({pct}%)")
                        st.progress(min(1.0, max(0.0, float(score))))

            st.caption("ℹ️ Model predictions are AI-assisted estimates for wellness tracking, not clinical psychological assessments.")


def render() -> None:
    if not _require_auth():
        return

    st.markdown("## Emotional Tone & Sentiment Analysis")
    st.markdown(
        "Analyse text sentiment using baseline VADER and fine-grained multi-label emotion classification (DistilBERT)."
    )
    st.markdown("---")

    tab_text, tab_file = st.tabs(["Text input", "File upload"])

    # ── Tab 1: text input ─────────────────────────────────────────────────────
    with tab_text:
        text_input = st.text_area(
            "Enter text to analyse",
            height=160,
            placeholder="Type or paste text here…",
            key="analysis_text",
        )
        if st.button("Analyse", key="btn_analyse_text"):
            if not text_input or not text_input.strip():
                st.error("Text must not be empty.")
            else:
                with st.spinner("Analysing…"):
                    try:
                        resp = api_client.analyze_text(st.session_state.token, text_input)
                    except Exception:
                        st.error("Could not reach the backend.")
                        return

                if resp["status_code"] == 200:
                    _render_results(resp["data"])
                elif resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = resp["data"].get("detail", "Analysis failed.")
                    st.error(detail)

    # ── Tab 2: file upload ────────────────────────────────────────────────────
    with tab_file:
        uploaded = st.file_uploader(
            "Upload a .txt or .csv file (max 2 MB)",
            type=["txt", "csv"],
            key="analysis_file",
        )

        csv_column = ""
        if uploaded and uploaded.name.lower().endswith(".csv"):
            # Peek at headers to allow column selection
            raw = uploaded.read()
            uploaded.seek(0)
            try:
                detected_text = raw.decode("utf-8", errors="replace")
                reader = csv.DictReader(io.StringIO(detected_text))
                headers = reader.fieldnames or []
                if headers:
                    csv_column = st.selectbox(
                        "Select the text column",
                        options=list(headers),
                        key="csv_col_select",
                    )
            except Exception:
                pass

        if st.button("Analyse file", key="btn_analyse_file"):
            if not uploaded:
                st.error("Please upload a file first.")
            else:
                uploaded.seek(0)
                file_bytes = uploaded.read()
                with st.spinner("Analysing…"):
                    try:
                        resp = api_client.analyze_file(
                            st.session_state.token,
                            file_bytes,
                            uploaded.name,
                            csv_column=csv_column,
                        )
                    except Exception:
                        st.error("Could not reach the backend.")
                        return

                if resp["status_code"] == 200:
                    _render_results(resp["data"])
                elif resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = resp["data"].get("detail", "Analysis failed.")
                    st.error(detail)
