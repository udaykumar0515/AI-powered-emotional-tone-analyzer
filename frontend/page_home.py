"""
page_home.py – MoodMentor public welcome page.
Top row pairs an expanded editorial Hero Banner on the left with the 3-tab
Auth Side Panel (User Login, Admin Login, Register) on the right.
Sections below (Platform Capabilities, How It Works, Privacy & Responsible AI)
span the full page width with zero empty space when scrolling.
"""

import re
import streamlit as st
from frontend import api_client

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _render_html(html: str) -> None:
    cleaned = "\n".join(line.strip() for line in html.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


def _handle_login(email: str, password: str, *, expect_admin: bool) -> None:
    if not email.strip() or not password:
        st.error("Please provide both your email address and password.")
        return

    with st.spinner("Authenticating credentials…"):
        try:
            resp = api_client.login(email.strip(), password)
        except Exception:
            st.error("Could not reach backend API. Please verify the server is running.")
            return

    status = resp.get("status_code")
    if status == 200:
        token = resp["data"]["access_token"]
        try:
            me_resp = api_client.get_me(token)
            user_data = me_resp.get("data", {}) if me_resp.get("status_code") == 200 else {}
        except Exception:
            user_data = {}

        role = (user_data or {}).get("role", "user")

        if expect_admin and role != "admin":
            st.session_state.token = None
            st.session_state.user = None
            st.error("Access denied: This account does not have Administrator privileges.")
            return

        if not expect_admin and role == "admin":
            st.session_state.token = None
            st.session_state.user = None
            st.warning("Administrator accounts must sign in using the Admin Login tab.")
            return

        st.session_state.token = token
        st.session_state.user = user_data or {
            "email": email.strip(),
            "name": email.strip().split("@")[0].capitalize(),
            "role": role,
        }
        st.session_state.page = "admin_overview" if role == "admin" else "dashboard"
        st.rerun()
    elif status == 401:
        st.error("Incorrect email or password. Please try again.")
    elif status in (503, 504):
        st.error(resp.get("error", "Backend server is unavailable. Please verify port 8000."))
    else:
        st.error("Unable to sign in. Please verify your credentials.")


def _handle_register(
    name: str, email: str, password: str, *, as_admin: bool, admin_key: str
) -> None:
    errors: list[str] = []
    if not name.strip():
        errors.append("Please enter your full name.")
    if not email.strip() or not _EMAIL_RE.match(email.strip()):
        errors.append("Please enter a valid email address.")
    if not password or len(password) < 6:
        errors.append("Password must be at least 6 characters.")
    if as_admin and not admin_key.strip():
        errors.append("Please enter the Admin Setup Key to register an administrator.")

    if errors:
        for err in errors:
            st.error(err)
        return

    with st.spinner("Creating your private account…"):
        try:
            if as_admin:
                resp = api_client.register_admin(name.strip(), email.strip(), password, admin_key.strip())
            else:
                resp = api_client.register(name.strip(), email.strip(), password)
        except Exception:
            st.error("Could not reach backend API. Is the server running?")
            return

    code = resp.get("status_code")
    if code == 201:
        st.success("Account created! Switch to User Login (or Admin Login) to sign in.")
    elif code == 403:
        st.error(resp.get("data", {}).get("detail", "Invalid admin setup key."))
    elif code == 409:
        st.error("An account with this email address is already registered.")
    elif code in (503, 504):
        st.error(resp.get("error", "Backend server is unavailable."))
    elif code == 422:
        st.error(f"Validation error: {resp.get('data', {}).get('detail', 'Invalid input.')}")
    else:
        st.error("Registration could not be completed. Please try again.")


def render() -> None:
    if st.session_state.token:
        role = (st.session_state.user or {}).get("role", "user")
        st.session_state.page = "admin_overview" if role == "admin" else "dashboard"
        st.rerun()

    is_dark = bool(st.session_state.get("dark_mode", False))

    if is_dark:
        card_bg = "#1c1827"
        card_border = "#362e45"
        subtle_bg = "#221d30"
        heading = "#f5e6f3"
        text_sec = "#a098ad"
        accent = "#c06c84"
        input_bg = "#221d30"
        input_border = "#362e45"
        input_text = "#f3ecf6"
        shadow = "0 10px 26px rgba(0, 0, 0, 0.45)"
        hero_grad = (
            "radial-gradient(circle at 88% 18%, rgba(192, 108, 132, 0.18), transparent 46%), "
            "radial-gradient(circle at 12% 88%, rgba(126, 59, 117, 0.22), transparent 50%), "
            "linear-gradient(135deg, #1d1829 0%, #15111f 100%)"
        )
        quote_bg = "rgba(34, 29, 48, 0.72)"
    else:
        card_bg = "#ffffff"
        card_border = "#eae5ef"
        subtle_bg = "#f6f3f9"
        heading = "#4a2545"
        text_sec = "#5a5f73"
        accent = "#4a2545"
        input_bg = "#ffffff"
        input_border = "#dcd5e2"
        input_text = "#2b2d42"
        shadow = "0 10px 24px rgba(74, 37, 69, 0.06)"
        hero_grad = (
            "radial-gradient(circle at 90% 15%, rgba(192, 108, 132, 0.14), transparent 46%), "
            "radial-gradient(circle at 10% 88%, rgba(74, 37, 69, 0.08), transparent 52%), "
            "linear-gradient(135deg, #ffffff 0%, #faf6f9 100%)"
        )
        quote_bg = "rgba(255, 255, 255, 0.78)"

    st.markdown(
        f"""
<style>
.mm-hero-art {{
    position: relative;
    background: {hero_grad};
    border: 1px solid {card_border};
    border-radius: 18px;
    padding: 2.55rem 2.4rem 2.35rem 2.4rem;
    box-shadow: {shadow};
    overflow: hidden;
    min-height: 455px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}}
.mm-hero-art::after {{
    content: "”";
    position: absolute;
    right: 28px;
    top: -10px;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 8.5rem;
    line-height: 1;
    color: {accent};
    opacity: 0.08;
    pointer-events: none;
}}
.mm-hero-pillars {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 1.4rem;
}}
.mm-hero-pillar {{
    flex: 1 1 165px;
    background: {quote_bg};
    border: 1px solid {card_border};
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
    font-size: 0.84rem;
    color: {text_sec};
}}
.mm-editorial-quote {{
    margin-top: 1.35rem;
    background: {quote_bg};
    border: 1px solid {card_border};
    border-left: 3.5px solid #c06c84;
    border-radius: 0 10px 10px 0;
    padding: 0.85rem 1.05rem;
    font-family: Georgia, "Times New Roman", serif;
    font-style: italic;
    font-size: 0.96rem;
    color: {heading};
}}
.mm-side-auth-hdr {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-top: 4px solid #c06c84;
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: {shadow};
}}
.mm-step-card {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-top: 3px solid #c06c84;
    border-radius: 12px;
    padding: 1.25rem 1.35rem;
    box-shadow: {shadow};
    height: 100%;
}}
div[data-testid="stForm"] {{
    background: {card_bg} !important;
    border: 1px solid {card_border} !important;
    border-radius: 14px !important;
    padding: 1.2rem 1.35rem 1.3rem 1.35rem !important;
    box-shadow: {shadow} !important;
}}
div[data-baseweb="input"] {{
    background-color: {input_bg} !important;
    border: 1.5px solid {input_border} !important;
    border-radius: 10px !important;
}}
.stTextInput input, input[type="password"], input[type="text"] {{
    color: {input_text} !important;
    -webkit-text-fill-color: {input_text} !important;
}}
</style>
""",
        unsafe_allow_html=True,
    )

    # ── Top Split Row: Expanded Hero Banner + Side Auth Panel ─────────────────
    hero_col, side_panel = st.columns([1.48, 0.88], gap="large", vertical_alignment="top")

    with hero_col:
        _render_html(
            f"""
<div class="mm-hero-art">
    <div>
        <div style="display: inline-flex; align-items: center; gap: 8px; padding: 5px 15px; border-radius: 9999px; background: rgba(192, 108, 132, 0.14); color: #c06c84; font-size: 0.84rem; font-weight: 700; margin-bottom: 14px;">
            💬 AI-Powered Emotional Tone &amp; Wellness Platform
        </div>
        <h1 style="font-size: 2.65rem; font-weight: 800; color: {heading}; line-height: 1.14; margin: 0 0 0.9rem 0; letter-spacing: -0.025em;">
            Reflect with Nuance.<br>Build Mindful Habits.
        </h1>
        <p style="font-size: 1.05rem; color: {text_sec}; line-height: 1.65; margin: 0; max-width: 92%;">
            MoodMentor helps teams and individuals understand emotional tone in written messages and reflection logs
            using fine-grained transformer classification, VADER baseline polarity, responsible AI guardrails, and
            actionable micro-practices tailored to how your day actually felt.
        </p>
    </div>

    <div>
        <div class="mm-hero-pillars">
            <div class="mm-hero-pillar">
                <strong style="color: {heading}; display: block; margin-bottom: 2px;">🎭 6-Class Nuance</strong>
                Joy, Calm, Sadness, Anger, Fear &amp; Surprise with calibrated confidence scores.
            </div>
            <div class="mm-hero-pillar">
                <strong style="color: {heading}; display: block; margin-bottom: 2px;">🌱 Habit Loop</strong>
                Low-friction 2–5 minute practices matched to emotional patterns over time.
            </div>
            <div class="mm-hero-pillar">
                <strong style="color: {heading}; display: block; margin-bottom: 2px;">🔒 Isolated &amp; Safe</strong>
                Private member logs stay encrypted while Admin telemetry keeps identity masked.
            </div>
        </div>
        <div class="mm-editorial-quote">
            "Between stimulus and response there is a space—clear language helps you find it before stress picks the reply."
        </div>
    </div>
</div>
"""
        )

    with side_panel:
        _render_html(
            f"""
<div class="mm-side-auth-hdr">
    <div style="font-weight: 800; font-size: 1.25rem; color: {heading}; letter-spacing: -0.015em;">
        Access Mood<span style="color: #c06c84;">Mentor</span>
    </div>
    <div style="font-size: 0.85rem; color: {text_sec}; margin-top: 3px;">
        Sign in as a member, open the detached Admin Portal, or create an account.
    </div>
</div>
"""
        )

        tab_user, tab_admin, tab_signup = st.tabs(
            ["👤 User Login", "🛡️ Admin Login", "✨ Register"]
        )

        with tab_user:
            with st.form("home_user_login_form", border=False):
                _render_html(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="font-weight: 700; font-size: 1.02rem; color: {heading};">Member Sign In</div>
    <div style="font-size: 0.83rem; color: {text_sec};">
        View your personal reflections, trends, and habits.
    </div>
</div>
"""
                )
                u_email = st.text_input(
                    "Email Address",
                    placeholder="name@email.com",
                    key="auth_user_email",
                )
                u_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="••••••••",
                    key="auth_user_password",
                )
                u_submit = st.form_submit_button(
                    "Sign In to Dashboard →", use_container_width=True
                )
            if u_submit:
                _handle_login(u_email, u_password, expect_admin=False)

        with tab_admin:
            with st.form("home_admin_login_form", border=False):
                _render_html(
                    f"""
<div style="background: {subtle_bg}; border: 1px solid {card_border}; border-left: 4px solid {accent}; border-radius: 8px; padding: 9px 11px; margin-bottom: 12px;">
    <div style="font-weight: 700; font-size: 0.93rem; color: {heading};">Restricted Admin Portal</div>
    <div style="font-size: 0.80rem; color: {text_sec}; margin-top: 2px;">
        Platform telemetry, team sentiment moving average, model F1 metrics, and rejected suggestions.
    </div>
</div>
"""
                )
                a_email = st.text_input(
                    "Administrator Email",
                    placeholder="admin@email.com",
                    key="auth_admin_email",
                )
                a_password = st.text_input(
                    "Administrator Password",
                    type="password",
                    placeholder="••••••••",
                    key="auth_admin_password",
                )
                a_submit = st.form_submit_button(
                    "Sign In as Administrator →", use_container_width=True
                )
            if a_submit:
                _handle_login(a_email, a_password, expect_admin=True)

        with tab_signup:
            with st.form("home_signup_form", border=False):
                _render_html(
                    f"""
<div style="margin-bottom: 10px;">
    <div style="font-weight: 700; font-size: 1.02rem; color: {heading};">Create Account</div>
    <div style="font-size: 0.83rem; color: {text_sec};">
        Register a member account or use an Admin Setup Key.
    </div>
</div>
"""
                )
                r_name = st.text_input("Full Name", placeholder="e.g. Sai Kiran", key="auth_reg_name")
                r_email = st.text_input("Email Address", placeholder="name@email.com", key="auth_reg_email")
                r_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="At least 6 characters",
                    key="auth_reg_pw",
                )
                r_as_admin = st.checkbox(
                    "Register as Administrator (Admin Setup Key)",
                    value=False,
                    key="auth_reg_admin_chk",
                )
                r_admin_key = ""
                if r_as_admin:
                    r_admin_key = st.text_input(
                        "Admin Setup Key",
                        type="password",
                        placeholder="Enter admin setup key",
                        key="auth_reg_admin_key",
                    )
                r_submit = st.form_submit_button("Create Account →", use_container_width=True)
            if r_submit:
                _handle_register(
                    r_name,
                    r_email,
                    r_password,
                    as_admin=r_as_admin,
                    admin_key=r_admin_key,
                )

    st.markdown("<hr style='margin: 1.75rem 0 1.4rem 0;'>", unsafe_allow_html=True)

    # ── Full-Width Section 1: Platform Capabilities & Deep NLP ────────────────
    st.markdown("<h3 style='margin-bottom: 0.35rem;'>🎭 Platform Capabilities &amp; Deep NLP</h3>", unsafe_allow_html=True)
    st.caption("Advanced multi-class neural emotion classification paired with evidence-based guidance.")

    f1, f2 = st.columns(2, gap="medium")
    with f1:
        _render_html(
            """
<div class="feature-box">
    <div class="feature-icon">🎭</div>
    <div class="feature-title">Fine-Grained 6-Class Emotion Recognition</div>
    <div class="feature-desc">
        Identifies nuanced emotional states—including Joy, Calm, Sadness, Anger, Fear, and Surprise—with
        continuous confidence scores [0.0 - 1.0], rather than flattening your text into an oversimplified positive or negative label.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">📊</div>
    <div class="feature-title">VADER Baseline Polarity Comparison</div>
    <div class="feature-desc">
        Compare deep transformer contextual predictions against rule-based VADER sentiment polarity side-by-side
        to uncover linguistic subtleties, sarcasm, and sentence sentiment dynamics.
    </div>
</div>
"""
        )
    with f2:
        _render_html(
            """
<div class="feature-box">
    <div class="feature-icon">💡</div>
    <div class="feature-title">Curated Wellness Micro-Actions</div>
    <div class="feature-desc">
        Receive tailored, low-friction micro-interventions across mindfulness, box-breathing, cognitive reframing,
        and movement resets mapped specifically to your detected emotional state.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">📁</div>
    <div class="feature-title">Single Entry, Batch CSV &amp; PDF Reports</div>
    <div class="feature-desc">
        Analyze individual reflection notes or upload batch text/CSV datasets up to 500 rows.
        Track personal emotional trends across 7-day, 30-day, and all-time windows and export PDF reports anytime.
    </div>
</div>
"""
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # ── Full-Width Section 2: How MoodMentor Works ────────────────────────────
    st.markdown("<h3 style='margin-bottom: 0.35rem;'>⚙️ How MoodMentor Works</h3>", unsafe_allow_html=True)
    st.caption("A private, 3-step loop from emotional expression to actionable habits.")

    w1, w2, w3 = st.columns(3, gap="medium")
    with w1:
        _render_html(
            """
<div class="mm-step-card">
    <div style="font-size: 0.78rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 1</div>
    <div class="feature-title">1. Express &amp; Reflect</div>
    <div class="feature-desc">
        Enter free-form reflection notes, email drafts, team communications, or upload plain text and CSV files.
        Your content is processed with strict privacy inside your authenticated session.
    </div>
</div>
"""
        )
    with w2:
        _render_html(
            """
<div class="mm-step-card">
    <div style="font-size: 0.78rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 2</div>
    <div class="feature-title">2. Dual Neural Inference</div>
    <div class="feature-desc">
        DistilBERT fine-tuned on GoEmotions maps tone into 6 canonical emotion confidences.
        In parallel, VADER evaluates baseline polarity while ethical crisis guardrails protect user safety.
    </div>
</div>
"""
        )
    with w3:
        _render_html(
            """
<div class="mm-step-card">
    <div style="font-size: 0.78rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 3</div>
    <div class="feature-title">3. Actionable Micro-Habits</div>
    <div class="feature-desc">
        Explore 2-to-5 minute curated wellness suggestions. Accept suggestions you plan to try or pass on others.
        Your dashboard visualizes reflection history and habit alignment over time.
    </div>
</div>
"""
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # ── Full-Width Section 3: Privacy, Ethics & Responsible AI ────────────────
    st.markdown("<h3 style='margin-bottom: 0.35rem;'>🛡️ Privacy, Ethics &amp; Responsible AI</h3>", unsafe_allow_html=True)
    st.caption("Enterprise-grade security standards and ethical boundaries built into every interaction.")

    p1, p2 = st.columns(2, gap="medium")
    with p1:
        _render_html(
            """
<div class="feature-box">
    <div class="feature-icon">🔒</div>
    <div class="feature-title">Private &amp; Isolated User Records</div>
    <div class="feature-desc">
        Your journal entries, reflections, and feedback belong solely to you. Records are isolated by user ID,
        passwords are encrypted with bcrypt, and the detached Admin Portal automatically redacts PII and journal text.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">⚠️</div>
    <div class="feature-title">Non-Diagnostic Self-Reflection Boundary</div>
    <div class="feature-desc">
        MoodMentor is designed purely as an AI self-reflection companion for workplace and personal well-being.
        It does not provide psychiatric diagnoses, medical treatments, or clinical evaluations.
    </div>
</div>
"""
        )
    with p2:
        _render_html(
            """
<div class="feature-box">
    <div class="feature-icon">🆘</div>
    <div class="feature-title">Automated Crisis Escalation Guardrails</div>
    <div class="feature-desc">
        If a reflection expresses critical distress or self-harm keywords, our safety layer immediately
        surfaces supportive crisis helpline contacts (including 988 Suicide &amp; Crisis Lifeline) with guidance to reach human care.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">🚫</div>
    <div class="feature-title">Zero Data Monetization</div>
    <div class="feature-desc">
        We never sell, monetize, or train third-party advertising models on your personal reflection notes or inputs.
        You retain full control to export or clear your analysis records anytime.
    </div>
</div>
"""
        )

    st.markdown("<hr style='margin: 2rem 0 1.1rem 0;'>", unsafe_allow_html=True)
    _render_html(
        """
<div style="text-align: center; color: #8c8fa1; font-size: 0.85rem; padding-bottom: 1.75rem;">
    <strong>MoodMentor: AI-Based Employee Wellness Management Platform</strong><br>
    Infosys Springboard Virtual Internship 7.0
</div>
"""
    )
