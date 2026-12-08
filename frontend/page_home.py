"""
page_home.py – MoodMentor public welcome page with editorial hero, original capability
& workflow cards, responsible-AI highlights, and a right-hand Auth Side Panel
(User Login, Admin Login, Register).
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
    padding: 2.1rem 2.2rem 1.8rem 2.2rem;
    box-shadow: {shadow};
    overflow: hidden;
    margin-bottom: 1.25rem;
}}
.mm-hero-art::after {{
    content: "”";
    position: absolute;
    right: 26px;
    top: -12px;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 7.5rem;
    line-height: 1;
    color: {accent};
    opacity: 0.08;
    pointer-events: none;
}}
.mm-editorial-quote {{
    margin-top: 1.25rem;
    background: {quote_bg};
    border: 1px solid {card_border};
    border-left: 3.5px solid #c06c84;
    border-radius: 0 10px 10px 0;
    padding: 0.75rem 1rem;
    font-family: Georgia, "Times New Roman", serif;
    font-style: italic;
    font-size: 0.94rem;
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
    padding: 1.05rem 1.15rem;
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

    main_col, side_panel = st.columns([1.48, 0.88], gap="large", vertical_alignment="top")

    # ── Left / Main Column: MoodMentor's Original Front Page ──────────────────
    with main_col:
        _render_html(
            f"""
<div class="mm-hero-art">
    <div style="display: inline-flex; align-items: center; gap: 8px; padding: 4px 14px; border-radius: 9999px; background: rgba(192, 108, 132, 0.14); color: #c06c84; font-size: 0.82rem; font-weight: 700; margin-bottom: 12px;">
        💬 AI-Powered Emotional Tone &amp; Wellness Platform
    </div>
    <h1 style="font-size: 2.45rem; font-weight: 800; color: {heading}; line-height: 1.16; margin: 0 0 0.8rem 0; letter-spacing: -0.025em;">
        Reflect with Nuance. Build Mindful Habits.
    </h1>
    <p style="font-size: 1.02rem; color: {text_sec}; line-height: 1.62; margin: 0;">
        MoodMentor helps teams and individuals understand emotional tone in written messages and reflection logs
        using fine-grained transformer classification, responsible AI guardrails, and actionable micro-practices.
    </p>
    <div class="mm-editorial-quote">
        "Between stimulus and response there is a space—clear language helps you find it before stress picks the reply."
    </div>
</div>
"""
        )

        # Platform Capabilities (Original 2x2 MoodMentor Feature Cards)
        st.markdown("### 🎭 Platform Capabilities & Deep NLP")
        st.caption("Advanced multi-class neural emotion classification paired with evidence-based guidance.")

        f1, f2 = st.columns(2)
        with f1:
            _render_html(
                """
<div class="feature-box">
    <div class="feature-icon">🎭</div>
    <div class="feature-title">Fine-Grained 6-Class Emotion Recognition</div>
    <div class="feature-desc">
        Identifies nuanced emotional states—Joy, Calm, Sadness, Anger, Fear, and Surprise—with
        calibrated probabilities rather than flattening your thoughts into simple +/- labels.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">📊</div>
    <div class="feature-title">VADER Baseline Polarity Comparison</div>
    <div class="feature-desc">
        Compare deep DistilBERT contextual predictions against VADER sentiment polarity side-by-side
        to spot sarcasm, mixed feelings, and subtle tonal shifts.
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
        Receive tailored 2-to-5 minute practices across mindfulness, box-breathing, cognitive reframing,
        and movement resets mapped to your detected state.
    </div>
</div>
<div class="feature-box">
    <div class="feature-icon">📁</div>
    <div class="feature-title">Batch CSV Processing &amp; PDF Reports</div>
    <div class="feature-desc">
        Analyze single reflections or upload up to 500 batch entries at once, filter history by timeframe,
        and export polished PDF summaries anytime.
    </div>
</div>
"""
            )

        # How It Works (3-Step Flow)
        st.markdown("### ⚙️ How MoodMentor Works")
        w1, w2, w3 = st.columns(3)
        with w1:
            _render_html(
                """
<div class="mm-step-card">
    <div style="font-size: 0.76rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 1</div>
    <div class="feature-title">Express &amp; Reflect</div>
    <div class="feature-desc">
        Log reflection notes, email drafts, or CSV uploads privately inside your authenticated session.
    </div>
</div>
"""
            )
        with w2:
            _render_html(
                """
<div class="mm-step-card">
    <div style="font-size: 0.76rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 2</div>
    <div class="feature-title">Dual Neural Inference</div>
    <div class="feature-desc">
        DistilBERT scores 6 canonical emotions in parallel with VADER polarity and safety guardrails.
    </div>
</div>
"""
            )
        with w3:
            _render_html(
                """
<div class="mm-step-card">
    <div style="font-size: 0.76rem; font-weight: 700; color: #c06c84; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px;">Step 3</div>
    <div class="feature-title">Build Mindful Habits</div>
    <div class="feature-desc">
        Save micro-actions that work for you and track polarity trends across 7-day, 30-day, and all-time views.
    </div>
</div>
"""
            )

        st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

        # Compact Privacy & Responsible AI Bar
        p1, p2 = st.columns(2)
        with p1:
            _render_html(
                """
<div class="feature-box">
    <div class="feature-title">🔒 Private Journals &amp; Redacted Governance</div>
    <div class="feature-desc">
        Reflections stay strictly isolated per user ID. The detached Admin Portal masks user identities and
        journal text while monitoring platform quality.
    </div>
</div>
"""
            )
        with p2:
            _render_html(
                """
<div class="feature-box">
    <div class="feature-title">🆘 Responsible Guardrails &amp; Non-Diagnostic Scope</div>
    <div class="feature-desc">
        Crisis keyword triggers surface helpline guidance immediately. Built for workplace self-reflection—never
        clinical diagnosis or data monetization.
    </div>
</div>
"""
            )

    # ── Right Side Panel: User Login / Admin Login / Register ─────────────────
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

    st.markdown("<hr style='margin: 2rem 0 1rem 0;'>", unsafe_allow_html=True)
    _render_html(
        """
<div style="text-align: center; color: #8c8fa1; font-size: 0.84rem; padding-bottom: 1.5rem;">
    <strong>MoodMentor: AI-Based Employee Wellness Management Platform</strong><br>
    Infosys Springboard Virtual Internship 7.0
</div>
"""
    )
