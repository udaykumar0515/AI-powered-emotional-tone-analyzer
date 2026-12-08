"""
page_home.py – Auth-first opening page for MoodMentor.
Split layout with a calm wellness sanctuary intro on the left and a
3-tab Auth Card (User Login, Admin Login, Sign Up) on the right.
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
    # Already logged in -> route cleanly based on role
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
        badge_bg = "#2b1f36"
        badge_border = "#4a345e"
        input_bg = "#221d30"
        input_border = "#362e45"
        input_text = "#f3ecf6"
        shadow = "0 12px 30px rgba(0, 0, 0, 0.45)"
    else:
        card_bg = "#ffffff"
        card_border = "#eae5ef"
        subtle_bg = "#f6f3f9"
        heading = "#4a2545"
        text_sec = "#5a5f73"
        accent = "#4a2545"
        badge_bg = "#f6f2f8"
        badge_border = "#e2d8e6"
        input_bg = "#ffffff"
        input_border = "#dcd5e2"
        input_text = "#2b2d42"
        shadow = "0 12px 28px rgba(74, 37, 69, 0.06)"

    st.markdown(
        f"""
<style>
@keyframes mmBreathe {{
    0%, 100% {{ transform: scale(0.92); opacity: 0.72; }}
    50% {{ transform: scale(1.12); opacity: 1.0; }}
}}
.mm-split-hero {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-radius: 18px;
    padding: 2rem 2rem 1.75rem 2rem;
    box-shadow: {shadow};
}}
.mm-sanctuary-box {{
    background: {subtle_bg};
    border: 1px solid {card_border};
    border-radius: 14px;
    padding: 1.35rem 1.4rem;
    margin-top: 1.35rem;
    text-align: center;
}}
.mm-breathe-ring {{
    width: 66px;
    height: 66px;
    margin: 0.4rem auto 0.85rem auto;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(192, 108, 132, 0.35), rgba(74, 37, 69, 0.14));
    border: 2px solid #c06c84;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    animation: mmBreathe 6s ease-in-out infinite;
}}
.mm-trust-row {{
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    margin-top: 1.25rem;
}}
.mm-trust-pill {{
    flex: 1 1 160px;
    background: {subtle_bg};
    border: 1px solid {card_border};
    border-radius: 10px;
    padding: 0.75rem 0.9rem;
    font-size: 0.84rem;
    color: {text_sec};
}}
.mm-auth-header {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-radius: 16px 16px 0 0;
    border-bottom: none;
    padding: 1.35rem 1.5rem 0.75rem 1.5rem;
    text-align: center;
}}
div[data-testid="stForm"] {{
    background: {card_bg} !important;
    border: 1px solid {card_border} !important;
    border-radius: 14px !important;
    padding: 1.25rem 1.4rem 1.35rem 1.4rem !important;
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

    col_left, col_right = st.columns([1.15, 1.0], gap="large", vertical_alignment="top")

    with col_left:
        _render_html(
            f"""
<div class="mm-split-hero">
    <div style="display: inline-flex; align-items: center; gap: 8px; padding: 5px 14px; border-radius: 9999px; background: {badge_bg}; border: 1px solid {badge_border}; color: #c06c84; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; margin-bottom: 14px;">
        💬 Serene Emotional Tone &amp; Workplace Wellness
    </div>
    <h1 style="font-size: 2.35rem; font-weight: 800; color: {heading}; line-height: 1.18; margin: 0 0 0.85rem 0; letter-spacing: -0.025em;">
        Cultivate Inner Calm.<br>Understand Every Nuance.
    </h1>
    <p style="font-size: 1.02rem; color: {text_sec}; line-height: 1.62; margin: 0;">
        Step into a confidential reflection workspace powered by 6-class DistilBERT emotion recognition,
        VADER baseline polarity, and actionable micro-habits—with strict separation between private user
        journals and platform governance.
    </p>
    <div class="mm-sanctuary-box">
        <div style="font-size: 0.74rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #c06c84; margin-bottom: 4px;">
            Sanctuary Rhythm
        </div>
        <div class="mm-breathe-ring">🪷</div>
        <div style="font-size: 0.92rem; font-weight: 600; color: {heading};">
            Breathe in calm — Release what weighs on you.
        </div>
        <div style="font-size: 0.80rem; color: {text_sec}; margin-top: 3px;">
            Inhale 4s · Hold 4s · Exhale 4s · Grounding Check-In
        </div>
    </div>
    <div class="mm-trust-row">
        <div class="mm-trust-pill">
            <strong style="color: {heading}; display: block; margin-bottom: 2px;">🔒 Private Journals</strong>
            Entries stay strictly isolated per account and redacted in Admin governance views.
        </div>
        <div class="mm-trust-pill">
            <strong style="color: {heading}; display: block; margin-bottom: 2px;">🎭 6-Class Deep NLP</strong>
            Detects Joy, Calm, Sadness, Anger, Fear &amp; Surprise with calibrated thresholds.
        </div>
        <div class="mm-trust-pill">
            <strong style="color: {heading}; display: block; margin-bottom: 2px;">🛡️ Detached Admin Portal</strong>
            Separate governance workspace for model metrics, feedback, and sentiment pulse.
        </div>
    </div>
</div>
"""
        )

    with col_right:
        _render_html(
            f"""
<div style="text-align: center; padding: 0.35rem 0 0.75rem 0;">
    <h2 style="margin: 0; font-size: 1.75rem; font-weight: 800; color: {heading}; letter-spacing: -0.02em;">
        Mood<span style="color: #c06c84;">Mentor</span>
    </h2>
    <p style="margin: 4px 0 0 0; font-size: 0.90rem; color: {text_sec};">
        Emotional Wellness &amp; Governance Portal
    </p>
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
<div style="margin-bottom: 12px;">
    <div style="font-weight: 700; font-size: 1.05rem; color: {heading};">Member Sign In</div>
    <div style="font-size: 0.86rem; color: {text_sec};">
        Sign in to access your private reflections, polarity trends, and wellness habits.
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
                    "Sign In to User Dashboard →", use_container_width=True
                )
            if u_submit:
                _handle_login(u_email, u_password, expect_admin=False)

        with tab_admin:
            with st.form("home_admin_login_form", border=False):
                _render_html(
                    f"""
<div style="background: {subtle_bg}; border: 1px solid {card_border}; border-left: 4px solid {accent}; border-radius: 8px; padding: 10px 12px; margin-bottom: 14px;">
    <div style="font-weight: 700; font-size: 0.96rem; color: {heading};">Restricted Governance Access</div>
    <div style="font-size: 0.83rem; color: {text_sec}; margin-top: 2px;">
        Dedicated portal for administrators to monitor team sentiment pulse, model F1 metrics, API latency, and rejected suggestions. Private user journals remain redacted.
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
<div style="margin-bottom: 12px;">
    <div style="font-weight: 700; font-size: 1.05rem; color: {heading};">Create Your Account</div>
    <div style="font-size: 0.86rem; color: {text_sec};">
        Join MoodMentor as a member or register an administrator with an Admin Setup Key.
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
                    "Register as Administrator (requires Admin Setup Key)",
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
