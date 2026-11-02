"""
page_home.py – Public landing page for MoodMentor Milestone 2.
"""

import streamlit as st


def render() -> None:
    # Hero Section
    st.markdown(
        """
<div class="hero-card">
    <h1 class="hero-title">AI-Powered Emotional Tone Analyzer</h1>
    <p class="hero-sub">
        MoodMentor helps teams and individuals understand emotional expression with nuanced transformer 
        classification, responsible AI guardrails, and actionable self-reflection insights.
    </p>
</div>
<div style='height: 1.5rem;'></div>
""",
        unsafe_allow_html=True,
    )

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
        Identifies nuanced emotional states—including Joy, Sadness, Anger, Fear, Surprise, and Neutral—with 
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
        side-by-side to understand contextual complexity and linguistic nuances.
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
    <div class="feature-title">Responsible AI Guardrails</div>
    <div class="feature-desc">
        Equipped with ethical escalation safeguards to detect urgent crisis distress signals, 
        transparent calibration indicators, and clear wellness disclaimers.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            """
<div class="feature-box">
    <div class="feature-icon">📁</div>
    <div class="feature-title">Batch & History Tracking</div>
    <div class="feature-desc">
        Analyze individual reflection notes or upload batch text/CSV datasets. Track personal emotional 
        trends and reflection history over time securely.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<hr style='margin: 2.5rem 0 1.5rem 0;'>", unsafe_allow_html=True)

    # Footer note
    st.markdown(
        """
<div style="text-align: center; color: #8c8fa1; font-size: 0.85rem; padding-bottom: 2rem;">
    <strong>MoodMentor: AI-Based Employee Wellness Management Platform</strong><br>
    Infosys Springboard Virtual Internship 7.0 • Milestone 2 Implementation
</div>
""",
        unsafe_allow_html=True,
    )
