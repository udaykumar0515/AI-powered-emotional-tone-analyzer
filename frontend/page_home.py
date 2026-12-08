"""
page_home.py – Original editorial split opening page for MoodMentor.
Left column features original MoodMentor copy, a bespoke static SVG "Six Undertones"
art composition, and tone palette. Right column provides the 3-tab Auth Card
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


def _artwork_svg(is_dark: bool) -> str:
    """Original MoodMentor 'Six Undertones' abstract editorial vector composition."""
    canvas_bg = "#171321" if is_dark else "#fbf7f2"
    frame_stroke = "#362e45" if is_dark else "#e6dfd7"
    ink_subtle = "#a098ad" if is_dark else "#7c7285"
    plum = "#96478c" if is_dark else "#4a2545"
    rose = "#c06c84"
    sage = "#34d399" if is_dark else "#2d6a4f"
    cobalt = "#60a5fa" if is_dark else "#2b6cb0"
    amber = "#fbbf24" if is_dark else "#d69e2e"
    violet = "#a78bfa" if is_dark else "#6b46c1"
    crimson = "#f87171" if is_dark else "#c53030"

    return f"""
<div style="background: {canvas_bg}; border: 1px solid {frame_stroke}; border-radius: 16px; padding: 14px 16px 12px 16px; margin: 1.35rem 0 1.15rem 0;">
    <svg viewBox="0 0 560 220" style="width: 100%; height: auto; display: block;">
        <defs>
            <linearGradient id="mmHorizon" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="{plum}" stop-opacity="0.22" />
                <stop offset="50%" stop-color="{rose}" stop-opacity="0.18" />
                <stop offset="100%" stop-color="{amber}" stop-opacity="0.14" />
            </linearGradient>
        </defs>

        <!-- Minimalist Horizon Mat -->
        <rect x="4" y="4" width="552" height="212" rx="12" fill="url(#mmHorizon)" stroke="{frame_stroke}" stroke-width="1" />

        <!-- Flowing Layered Emotional Ribbons -->
        <path d="M 18 158 C 115 95, 205 182, 310 112 C 395 55, 470 120, 542 74"
              fill="none" stroke="{plum}" stroke-width="2.6" stroke-opacity="0.72" />
        <path d="M 18 176 C 130 132, 220 74, 332 136 C 415 180, 480 96, 542 126"
              fill="none" stroke="{rose}" stroke-width="2.2" stroke-opacity="0.82" />
        <path d="M 18 124 C 95 162, 185 58, 285 96 C 375 130, 455 44, 542 94"
              fill="none" stroke="{cobalt}" stroke-width="1.6" stroke-dasharray="5,5" stroke-opacity="0.65" />

        <!-- Soft Overlapping Abstract Sun & Moon Orbs -->
        <circle cx="132" cy="96" r="46" fill="{sage}" fill-opacity="0.16" stroke="{sage}" stroke-opacity="0.35" stroke-width="1" />
        <circle cx="248" cy="122" r="54" fill="{rose}" fill-opacity="0.16" stroke="{rose}" stroke-opacity="0.35" stroke-width="1" />
        <circle cx="364" cy="92" r="48" fill="{violet}" fill-opacity="0.16" stroke="{violet}" stroke-opacity="0.35" stroke-width="1" />
        <circle cx="446" cy="126" r="36" fill="{amber}" fill-opacity="0.18" stroke="{amber}" stroke-opacity="0.4" stroke-width="1" />

        <!-- Fine Constellation Reference Dots -->
        <circle cx="96" cy="134" r="5" fill="{sage}" />
        <circle cx="176" cy="98" r="5" fill="{plum}" />
        <circle cx="268" cy="134" r="5.5" fill="{cobalt}" />
        <circle cx="348" cy="92" r="5" fill="{violet}" />
        <circle cx="426" cy="118" r="5" fill="{amber}" />
        <circle cx="496" cy="86" r="4.5" fill="{crimson}" />

        <!-- Subtle Gallery Caption Inside Frame -->
        <text x="22" y="28" font-size="10.5" font-weight="600" letter-spacing="1.6" fill="{ink_subtle}">SPECTRUM STUDY · SIX EMOTIONAL CURRENTS</text>
        <text x="538" y="198" font-size="10" text-anchor="end" fill="{ink_subtle}">MoodMentor Studio</text>
    </svg>
</div>
"""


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
        shadow = "0 12px 30px rgba(0, 0, 0, 0.45)"
        dot_border = "#362e45"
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
        shadow = "0 12px 28px rgba(74, 37, 69, 0.06)"
        dot_border = "#e5ded6"

    st.markdown(
        f"""
<style>
.mm-editorial-panel {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-radius: 18px;
    padding: 2.1rem 2.15rem 1.85rem 2.15rem;
    box-shadow: {shadow};
}}
.mm-tone-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 0.4rem;
    margin-bottom: 1.1rem;
}}
.mm-tone-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px;
    border-radius: 9999px;
    background: {subtle_bg};
    border: 1px solid {dot_border};
    font-size: 0.80rem;
    font-weight: 600;
    color: {heading};
}}
.mm-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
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

    col_left, col_right = st.columns([1.2, 0.95], gap="large", vertical_alignment="top")

    with col_left:
        artwork = _artwork_svg(is_dark)
        _render_html(
            f"""
<div class="mm-editorial-panel">
    <div style="font-size: 0.76rem; font-weight: 700; letter-spacing: 0.10em; text-transform: uppercase; color: #c06c84; margin-bottom: 10px;">
        MoodMentor · Emotional Tone Studio
    </div>
    <h1 style="font-size: 2.38rem; font-weight: 800; color: {heading}; line-height: 1.16; margin: 0 0 0.8rem 0; letter-spacing: -0.025em;">
        Words carry weather.<br>We help you map the forecast.
    </h1>
    <p style="font-size: 1.01rem; color: {text_sec}; line-height: 1.62; margin: 0;">
        Most days aren't purely good or bad—they're a mix of relief, quiet pressure, and unexpected sparks.
        MoodMentor reads six nuanced emotional tones alongside sentiment polarity, then turns your entries into
        small, practical micro-habits that actually fit a busy workday.
    </p>

    {artwork}

    <div class="mm-tone-strip">
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#2d6a4f;"></span>Joy</span>
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#64748b;"></span>Calm</span>
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#2b6cb0;"></span>Sadness</span>
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#c53030;"></span>Anger</span>
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#6b46c1;"></span>Fear</span>
        <span class="mm-tone-chip"><span class="mm-dot" style="background:#d69e2e;"></span>Surprise</span>
    </div>

    <div style="border-top: 1px solid {card_border}; padding-top: 0.85rem; font-size: 0.83rem; color: {text_sec}; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
        <span>6-Class DistilBERT + VADER Polarity</span>
        <span>Private Per-Account Journals · Redacted Admin Portal</span>
    </div>
</div>
"""
        )

    with col_right:
        _render_html(
            f"""
<div style="text-align: center; padding: 0.25rem 0 0.7rem 0;">
    <h2 style="margin: 0; font-size: 1.7rem; font-weight: 800; color: {heading}; letter-spacing: -0.02em;">
        Welcome to Mood<span style="color: #c06c84;">Mentor</span>
    </h2>
    <p style="margin: 4px 0 0 0; font-size: 0.88rem; color: {text_sec};">
        Choose your workspace or create an account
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
    <div style="font-weight: 700; font-size: 1.04rem; color: {heading};">Member Sign In</div>
    <div style="font-size: 0.85rem; color: {text_sec};">
        Open your personal journal, mood forecast trends, and saved habits.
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
    <div style="font-weight: 700; font-size: 0.95rem; color: {heading};">Administrator Portal</div>
    <div style="font-size: 0.82rem; color: {text_sec}; margin-top: 2px;">
        Separate governance space for team sentiment moving averages, F1 model metrics, rejected suggestions, and API telemetry. Private member entries stay masked.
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
    <div style="font-weight: 700; font-size: 1.04rem; color: {heading};">Create Your Account</div>
    <div style="font-size: 0.85rem; color: {text_sec};">
        Start tracking reflections privately in under a minute.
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
