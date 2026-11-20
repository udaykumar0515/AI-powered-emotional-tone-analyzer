"""
page_home.py – Public landing page for MoodMentor.
Includes Features, How It Works, and Privacy & Responsible AI sections.
"""

import streamlit as st


def render() -> None:
    # Read active section filter from session state
    active_section = st.session_state.get("home_section", "all")

    # ── Hero Section ──────────────────────────────────────────────────────────
    st.markdown(
        """
<div class="hero-card">
    <div style="display: inline-flex; align-items: center; gap: 8px; padding: 4px 14px; border-radius: 9999px; background: rgba(192, 108, 132, 0.12); color: #c06c84; font-size: 0.85rem; font-weight: 700; margin-bottom: 12px;">
        💬 AI-Powered Emotional Tone & Wellness Platform
    </div>
    <h1 class="hero-title">Reflect with Nuance. Build Mindful Habits.</h1>
    <p class="hero-sub">
        MoodMentor helps teams and individuals understand emotional tone in written messages and reflection logs 
        using fine-grained transformer classification, responsible AI guardrails, and actionable micro-practices.
    </p>
</div>
""",
        unsafe_allow_html=True,
    )

    # Hero Quick Action CTAs
    h_col1, h_col2, h_col3 = st.columns([1.5, 1.2, 1.5])
    with h_col2:
        btn_c1, btn_c2 = st.columns(2)
        with btn_c1:
            if st.button("Get Started", key="hero_btn_register", use_container_width=True):
                st.session_state.page = "register"
                st.rerun()
        with btn_c2:
            if st.button("→ Sign In", key="hero_btn_login", use_container_width=True):
                st.session_state.page = "login"
                st.rerun()

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # Section Navigation Tabs / Quick Filter Pills
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    with p_col1:
        if st.button("🌟 All Highlights", key="tab_sec_all", use_container_width=True, type="primary" if active_section == "all" else "secondary"):
            st.session_state.home_section = "all"
            st.rerun()
    with p_col2:
        if st.button("🎭 Platform Features", key="tab_sec_feat", use_container_width=True, type="primary" if active_section == "features" else "secondary"):
            st.session_state.home_section = "features"
            st.rerun()
    with p_col3:
        if st.button("⚙️ How It Works", key="tab_sec_how", use_container_width=True, type="primary" if active_section == "how" else "secondary"):
            st.session_state.home_section = "how"
            st.rerun()
    with p_col4:
        if st.button("🛡️ Privacy & Trust", key="tab_sec_priv", use_container_width=True, type="primary" if active_section == "privacy" else "secondary"):
            st.session_state.home_section = "privacy"
            st.rerun()

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # ── Section 1: Platform Capabilities & Features ───────────────────────────
    if active_section in ("all", "features"):
        st.markdown("<h3 style='color: #4a2545; margin-bottom: 0.5rem;'>🎭 Platform Capabilities & Deep NLP</h3>", unsafe_allow_html=True)
        st.caption("Advanced multi-class neural emotion classification paired with evidence-based guidance.")

        fcol1, fcol2 = st.columns(2)
        with fcol1:
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">🎭</div>
    <div class="feature-title">Fine-Grained 6-Class Emotion Recognition</div>
    <div class="feature-desc">
        Identifies nuanced emotional states—including Joy, Sadness, Anger, Fear, Surprise, and Neutral—with 
        continuous confidence scores [0.0 - 1.0], rather than flattening your text into an oversimplified positive or negative label.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">📊</div>
    <div class="feature-title">VADER Baseline Polarity Comparison</div>
    <div class="feature-desc">
        Compare deep transformer contextual predictions against rule-based VADER sentiment polarity side-by-side 
        to uncover linguistic subtleties, sarcasm, and sentence sentiment dynamics.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

        with fcol2:
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">💡</div>
    <div class="feature-title">Curated Wellness Micro-Actions</div>
    <div class="feature-desc">
        Receive tailored, low-friction micro-interventions across mindfulness, box-breathing, cognitive reframing, 
        and movement resets mapped specifically to your detected emotional state.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">📁</div>
    <div class="feature-title">Single Entry & Batch CSV Processing</div>
    <div class="feature-desc">
        Analyze individual reflection notes or upload batch text/CSV datasets up to 500 rows. 
        Track personal emotional trends and reflection history over time securely.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # ── Section 2: How It Works ───────────────────────────────────────────────
    if active_section in ("all", "how"):
        st.markdown("<h3 style='color: #4a2545; margin-bottom: 0.5rem;'>⚙️ How MoodMentor Works</h3>", unsafe_allow_html=True)
        st.caption("A private, 3-step loop from emotional expression to actionable habits.")

        wcol1, wcol2, wcol3 = st.columns(3)
        with wcol1:
            st.markdown(
                """
<div class="feature-box" style="height: 100%;">
    <div style="font-size: 0.80rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px;">Step 1</div>
    <div class="feature-title">1. Express & Reflect</div>
    <div class="feature-desc">
        Enter free-form reflection notes, email drafts, team communications, or upload plain text and CSV files. 
        Your content is processed with strict privacy in your authenticated session.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
        with wcol2:
            st.markdown(
                """
<div class="feature-box" style="height: 100%;">
    <div style="font-size: 0.80rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px;">Step 2</div>
    <div class="feature-title">2. Dual Neural Inference</div>
    <div class="feature-desc">
        DistilBERT fine-tuned on GoEmotions maps tone into 6 canonical emotion confidences. 
        In parallel, VADER evaluates baseline polarity while ethical crisis guardrails ensure user safety.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
        with wcol3:
            st.markdown(
                """
<div class="feature-box" style="height: 100%;">
    <div style="font-size: 0.80rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px;">Step 3</div>
    <div class="feature-title">3. Actionable Micro-Habits</div>
    <div class="feature-desc">
        Explore 2-to-5 minute curated wellness suggestions. Accept suggestions you plan to try or pass on others. 
        Your dashboard visualizes your reflection history and habit alignment over time.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # ── Section 3: Privacy, Trust & Responsible AI ────────────────────────────
    if active_section in ("all", "privacy"):
        st.markdown("<h3 style='color: #4a2545; margin-bottom: 0.5rem;'>🛡️ Privacy, Ethics & Responsible AI</h3>", unsafe_allow_html=True)
        st.caption("Enterprise-grade security standards and ethical boundaries built into every interaction.")

        pcol1, pcol2 = st.columns(2)
        with pcol1:
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">🔒</div>
    <div class="feature-title">Private & Isolated User Records</div>
    <div class="feature-desc">
        Your journal entries, reflections, and feedback belong solely to you. All database records are strictly 
        isolated by user ID. Passwords are encrypted with bcrypt and sessions are secured by stateless JWT tokens.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">⚠️</div>
    <div class="feature-title">Non-Diagnostic Self-Reflection Boundary</div>
    <div class="feature-desc">
        MoodMentor is designed purely as an AI self-reflection companion for workplace and personal well-being. 
        It does not provide psychiatric diagnoses, medical treatments, or clinical evaluations.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
        with pcol2:
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">🆘</div>
    <div class="feature-title">Automated Crisis Escalation Guardrails</div>
    <div class="feature-desc">
        If a reflection expresses critical distress or self-harm keywords, our safety layer immediately 
        presents supportive crisis helpline contacts (including 988 Suicide & Crisis Lifeline) with guidance to reach human care.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
            st.markdown(
                """
<div class="feature-box">
    <div class="feature-icon">🚫</div>
    <div class="feature-title">Zero Data Monetization</div>
    <div class="feature-desc">
        We never sell, monetize, or train third-party advertising models on your personal reflection notes or inputs. 
        You have the freedom to clear your analysis records anytime.
    </div>
</div>
""",
                unsafe_allow_html=True,
            )

    st.markdown("<hr style='margin: 2.5rem 0 1.5rem 0;'>", unsafe_allow_html=True)

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown(
        """
<div style="text-align: center; color: #8c8fa1; font-size: 0.85rem; padding-bottom: 2rem;">
    <strong>MoodMentor: AI-Based Employee Wellness Management Platform</strong><br>
    Infosys Springboard Virtual Internship 7.0
</div>
""",
        unsafe_allow_html=True,
    )
