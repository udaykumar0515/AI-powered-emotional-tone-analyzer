"""
page_analysis.py – Text input and file upload emotion analysis page for Milestone 2.
"""

import csv
import io
from datetime import datetime, timezone
import streamlit as st
from frontend import api_client


def _require_auth() -> bool:
    if not st.session_state.token:
        st.warning("Please log in to use the emotion analysis tool.")
        if st.button("Go to login", key="analysis_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def _render_results(data: dict) -> None:
    """Display transformer-focused emotion results with secondary baseline comparison."""
    results = data.get("results", [])
    summary = data.get("summary", {})

    if len(results) > 1:
        st.markdown("### Batch Analysis Summary")
        cols = st.columns(3)
        cols[0].metric("Positive Sentiment", summary.get("Positive", 0))
        cols[1].metric("Negative Sentiment", summary.get("Negative", 0))
        cols[2].metric("Neutral Sentiment", summary.get("Neutral", 0))
        st.markdown("<hr style='margin: 1rem 0;'>", unsafe_allow_html=True)

    st.markdown("### Analysis Results")
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    for i, r in enumerate(results, 1):
        prefix = f"Sample #{i} — " if len(results) > 1 else ""
        label = r.get("sentiment_label", "Neutral")
        compound = r.get("compound_score", 0.0)
        dominant = r.get("dominant_emotion", "neutral").capitalize()
        crisis = r.get("crisis_flag", False)
        emotions = r.get("emotions", {})
        history_id = r.get("saved_history_id")

        header_title = f"{prefix}Dominant Tone: {dominant}  |  VADER: {label} ({compound:+.2f})"

        with st.expander(header_title, expanded=(len(results) == 1)):
            if crisis:
                st.error(
                    "⚠️ Safety Alert: The text contains indicators of severe emotional distress. "
                    "If you or someone you know needs support, please connect with a trusted friend, "
                    "licensed mental health professional, or crisis support lifeline."
                )

            # 1. Main Transformer Emotion Focus
            st.markdown(
                f"""
<div class="result-hero-card">
    <div style="font-size: 0.85rem; color: #5a5f73; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">
        Primary Emotional Tone (DistilBERT)
    </div>
    <div style="display: flex; align-items: baseline; gap: 12px; margin-top: 4px;">
        <span class="dominant-hero-pill emotion-{dominant.lower()}">{dominant}</span>
        <span style="font-size: 0.9rem; color: #6b7280;">Analyzed: {now_str}</span>
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown("**Original Text:**")
            st.text(r["original_text"][:500] + ("…" if len(r["original_text"]) > 500 else ""))

            col_emotion, col_baseline = st.columns([1.2, 0.8])

            with col_emotion:
                st.markdown("#### Emotion Category Confidences")
                st.caption("Continuous model confidence scores [0.0, 1.0] across canonical categories:")
                if emotions:
                    for emo, score in emotions.items():
                        pct = int(score * 100)
                        st.write(f"**{emo.capitalize()}** — {pct}%")
                        st.progress(min(1.0, max(0.0, float(score))))

            with col_baseline:
                st.markdown("#### Baseline Comparison")
                st.caption("Retained VADER rule-based polarity baseline:")
                st.markdown(f"**Classification:** `{label}`")
                st.metric("Compound Score", f"{compound:+.4f}")
                bcols = st.columns(3)
                bcols[0].metric("Pos", f"{r.get('positive_score', 0.0):.2f}")
                bcols[1].metric("Neg", f"{r.get('negative_score', 0.0):.2f}")
                bcols[2].metric("Neu", f"{r.get('neutral_score', 0.0):.2f}")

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
