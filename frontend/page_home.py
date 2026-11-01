"""
page_home.py – Public landing page for MoodMentor.
"""

import streamlit as st
from frontend import api_client


def render() -> None:
    # Backend status badge
    if not api_client.health():
        st.warning(
            "⚠️ Backend service is currently starting or unreachable. "
            "Please ensure the FastAPI service is active on port 8000."
        )

    # Hero Banner
    st.markdown(
        """
<div class="landing-hero">
    <div style="font-size: 0.9rem; font-weight: 600; color: #c06c84; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">
        AI-Powered Employee Wellness Platform
    </div>
    <h1 style="color: #4a2545; font-size: 2.3rem; margin: 0 0 12px 0; font-weight: 700; letter-spacing: -0.02em;">
        Understand Your Emotional Tone with Clarity
    </h1>
    <p style="color: #4a4e69; font-size: 1.08rem; line-height: 1.6; max-width: 680px; margin: 0 auto 24px auto;">
        MoodMentor helps teams and professionals reflect on communication nuances. 
        Go beyond simple positive or negative scores with fine-grained multi-label 
        emotion classification powered by state-of-the-art language models.
    </p>
</div>
""",
        unsafe_allow_html=True,
    )

    # Action Buttons
    c_btn1, c_btn2, _ = st.columns([1, 1, 2])
    with c_btn1:
        if st.button("Get Started", key="hero_register", use_container_width=True):
            st.session_state.page = "register"
            st.rerun()
    with c_btn2:
        if st.button("Sign In", key="hero_login", use_container_width=True):
            st.session_state.page = "login"
            st.rerun()

    st.markdown("<hr style='margin: 2.5rem 0 2rem 0;'>", unsafe_allow_html=True)

    # Core Capabilities Grid
    st.markdown("<h3 style='text-align: center; color: #4a2545; margin-bottom: 1.5rem;'>Platform Capabilities</h3>", unsafe_allow_html=True)

    fcol1, fcol2 = st.columns(2)
    with fcol1:
        st.markdown(
            """
<div class="feature-box">
    <div class="feature-icon">🎭</div>
    <div class="feature-title">Fine-Grained Emotion Recognition</div>
    <div class="feature-desc">
        Identifies nuanced emotional states—including Joy, Sadness, Anger, Fear, Love, and Surprise—with 
        continuous confidence scores, rather than flattening your text into a basic positive or negative label.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            """
<div class="feature-box">
    <div class="feature-icon">📊</div>
    <div class="feature-title">Baseline Comparison</div>
    <div class="feature-desc">
        Compare advanced transformer predictions against rule-based VADER sentiment scores 
        to understand how contextual language models handle subtle, mixed-emotion statements.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    with fcol2:
        st.markdown(
            """
<div class="feature-box">
    <div class="feature-icon">🛡️</div>
    <div class="feature-title">Private & Isolated History</div>
    <div class="feature-desc">
        Every analysis is encrypted and tied strictly to your authenticated account. 
        You have complete control to review past reflections or delete individual records at any time.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            """
<div class="feature-box">
    <div class="feature-icon">📂</div>
    <div class="feature-title">Bulk Text & File Upload</div>
    <div class="feature-desc">
        Reflect on individual journal thoughts or upload tabular datasets (.txt, .csv) 
        to process meeting transcripts, team feedback, or survey responses in bulk.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # How it works
    st.markdown(
        """
<div class="workflow-card">
    <h4 style="margin: 0 0 12px 0; color: #4a2545;">How MoodMentor Works</h4>
    <ol style="margin: 0; padding-left: 20px; color: #4a4e69; font-size: 0.95rem; line-height: 1.7;">
        <li><b>Text Ingestion:</b> Paste reflection text or upload a plain-text/CSV document.</li>
        <li><b>Linguistic Preprocessing:</b> spaCy & NLTK handle tokenization, lemmatization, and negation preservation.</li>
        <li><b>Dual Model Scoring:</b> DistilBERT generates multi-label probabilities while VADER provides polarity benchmarks.</li>
        <li><b>Private Reflection:</b> Review the visual confidence breakdown and save insights to your personal history.</li>
    </ol>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("<hr style='margin: 2rem 0 1rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "🌿 **Non-Clinical Wellness Disclaimer:** MoodMentor is an educational and workplace wellness reflection tool. "
        "It provides AI-driven natural language analytics and is not designed, intended, or certified to provide medical, "
        "psychological, psychiatric, or diagnostic advice."
    )
