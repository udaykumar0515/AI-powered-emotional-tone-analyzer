"""
app.py – MoodMentor Streamlit application entry point.
Milestone 2: Deep Emotion Classification & Calming Workplace Wellness Platform.
"""

import streamlit as st

st.set_page_config(
    page_title="MoodMentor – AI Wellness Platform",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Warm, Light, Calming Design System ─────────────────────────────────────────
st.markdown(
    """
<style>
/* Base theme overrides */
html, body, [data-testid="stAppViewContainer"] {
    background-color: #faf8f5 !important;
    color: #2b2d42 !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    z-index: 1 !important;
}

.block-container {
    max-width: 960px !important;
    padding-top: 3.5rem !important;
    padding-bottom: 4rem !important;
    margin: 0 auto !important;
}

/* Nav Brand */
.nav-brand {
    font-size: 1.45rem;
    font-weight: 800;
    color: #4a2545;
    letter-spacing: -0.025em;
    display: flex;
    align-items: center;
    gap: 8px;
    padding-top: 4px;
}

/* Typography */
h1, h2, h3, h4, h5, h6 {
    color: #4a2545 !important;
    letter-spacing: -0.015em;
}

p, span, label, div {
    color: #2b2d42;
}

/* Inputs & Form Elements */
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-baseweb="textarea"] {
    background-color: #ffffff !important;
    border: 1px solid #dcd5e2 !important;
    border-radius: 8px !important;
    transition: border-color 0.15s ease-in-out;
}

div[data-baseweb="input"]:focus-within,
div[data-baseweb="base-input"]:focus-within,
div[data-baseweb="textarea"]:focus-within {
    border-color: #4a2545 !important;
    box-shadow: 0 0 0 1px #4a2545 !important;
}

.stTextInput input,
.stTextArea textarea,
input, textarea {
    color: #2b2d42 !important;
    -webkit-text-fill-color: #2b2d42 !important;
    background-color: #ffffff !important;
    caret-color: #4a2545 !important;
    font-size: 0.95rem !important;
}

input::placeholder, textarea::placeholder {
    color: #8c8fa1 !important;
    -webkit-text-fill-color: #8c8fa1 !important;
    opacity: 1 !important;
}

/* Buttons */
.stButton > button {
    background-color: #4a2545 !important;
    color: #ffffff !important;
    border: 1px solid #4a2545 !important;
    border-radius: 8px !important;
    padding: 0.45rem 1.25rem !important;
    font-size: 0.92rem !important;
    font-weight: 600 !important;
    transition: all 0.15s ease-in-out !important;
}

.stButton > button:hover {
    background-color: #5f315a !important;
    border-color: #5f315a !important;
    color: #ffffff !important;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.18) !important;
}

/* Expander & Card Styles */
div[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #ebe5df !important;
    border-radius: 10px !important;
    margin-bottom: 0.85rem !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02) !important;
}

/* Dividers */
hr {
    border: none;
    border-top: 1px solid #e8e2dc;
    margin: 1.5rem 0;
}

/* Progress bar fill colors */
.stProgress > div > div > div > div {
    background-color: #c06c84 !important;
    border-radius: 4px !important;
}

/* Custom UI Cards */
.welcome-card {
    background: #f6f3f9;
    border: 1px solid #e8e0f0;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
}

.stat-card {
    background: #ffffff;
    border: 1px solid #eae5ef;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    box-shadow: 0 2px 5px rgba(74, 37, 69, 0.04);
}

.stat-title {
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #6b7280;
    font-weight: 600;
}

.stat-value {
    font-size: 1.85rem;
    font-weight: 700;
    color: #4a2545;
    margin-top: 4px;
}

.empty-card {
    background: #ffffff;
    border: 1px dashed #dcd5e2;
    border-radius: 12px;
    padding: 2.2rem 1.5rem;
    text-align: center;
    margin: 1rem 0;
}

.history-item-card {
    background: #ffffff;
    border: 1px solid #eae5ef;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.result-hero-card {
    background: #f6f3f9;
    border: 1px solid #e5deea;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 1rem;
}

.profile-header-card {
    display: flex;
    align-items: center;
    gap: 1.25rem;
    background: #f6f3f9;
    border: 1px solid #e8e0f0;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
}

.profile-avatar {
    width: 60px;
    height: 60px;
    border-radius: 50%;
    background: #4a2545;
    color: #ffffff;
    font-size: 1.35rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
}

.landing-hero {
    text-align: center;
    padding: 2.75rem 1.5rem;
    background: linear-gradient(180deg, #fbf9fc 0%, #faf8f5 100%);
    border-radius: 16px;
    margin-bottom: 1.5rem;
    border: 1px solid #f0eaf4;
}

.feature-box {
    background: #ffffff;
    border: 1px solid #eae5ef;
    border-radius: 12px;
    padding: 1.25rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 4px rgba(74, 37, 69, 0.03);
}

.feature-icon {
    font-size: 1.6rem;
    margin-bottom: 0.5rem;
}

.feature-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: #4a2545;
    margin-bottom: 0.35rem;
}

.feature-desc {
    font-size: 0.9rem;
    color: #5a5f73;
    line-height: 1.5;
}

/* Emotion Pills */
.emotion-pill {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 14px;
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: capitalize;
}

.dominant-hero-pill {
    display: inline-block;
    padding: 6px 16px;
    border-radius: 20px;
    font-size: 1.15rem;
    font-weight: 700;
    text-transform: capitalize;
}

.emotion-joy {
    background-color: #eef7ed;
    color: #2d6a4f;
    border: 1px solid #c7e9c0;
}

.emotion-sadness {
    background-color: #ebf3fa;
    color: #1d4e89;
    border: 1px solid #c5dbee;
}

.emotion-anger {
    background-color: #fdf0f0;
    color: #b91c1c;
    border: 1px solid #f8c8c8;
}

.emotion-fear {
    background-color: #f5eefb;
    color: #6930c3;
    border: 1px solid #dfc6f8;
}

.emotion-love {
    background-color: #fdf2f4;
    color: #c06c84;
    border: 1px solid #f7cdd6;
}

.emotion-surprise {
    background-color: #fff8ec;
    color: #b45309;
    border: 1px solid #fed7aa;
}

.emotion-neutral {
    background-color: #f3f4f6;
    color: #4b5563;
    border: 1px solid #e5e7eb;
}
</style>
""",
    unsafe_allow_html=True,
)

# ── Session State Defaults ────────────────────────────────────────────────────
if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "home"


def go(page: str) -> None:
    st.session_state.page = page
    st.rerun()


# ── Navigation Bar ────────────────────────────────────────────────────────────
def nav_bar() -> None:
    if st.session_state.token:
        cols = st.columns([2.5, 1.1, 1.1, 1.1, 1.1, 1.0])
        with cols[0]:
            st.markdown(
                "<div class='nav-brand'>🌿 MoodMentor</div>",
                unsafe_allow_html=True,
            )
        if cols[1].button("Dashboard", key="nav_dash", use_container_width=True):
            go("dashboard")
        if cols[2].button("Analysis", key="nav_analysis", use_container_width=True):
            go("analysis")
        if cols[3].button("History", key="nav_history", use_container_width=True):
            go("history")
        if cols[4].button("Profile", key="nav_profile", use_container_width=True):
            go("profile")
        if cols[5].button("Logout", key="nav_logout", use_container_width=True):
            st.session_state.token = None
            st.session_state.user = None
            go("home")
    else:
        cols = st.columns([4, 1.2, 1.2])
        with cols[0]:
            st.markdown(
                "<div class='nav-brand'>🌿 MoodMentor</div>",
                unsafe_allow_html=True,
            )
        if cols[1].button("Login", key="nav_login", use_container_width=True):
            go("login")
        if cols[2].button("Register", key="nav_register", use_container_width=True):
            go("register")
    st.markdown("---")


# ── Page Registration & Routing ───────────────────────────────────────────────
from frontend import (  # noqa: E402
    page_home,
    page_login,
    page_register,
    page_dashboard,
    page_analysis,
    page_history,
    page_profile,
)

page_map = {
    "home": page_home.render,
    "login": page_login.render,
    "register": page_register.render,
    "dashboard": page_dashboard.render,
    "analysis": page_analysis.render,
    "history": page_history.render,
    "profile": page_profile.render,
}

nav_bar()

# Route fallback: if logged in and on home, go to dashboard
current_page = st.session_state.page
if st.session_state.token and current_page == "home":
    current_page = "dashboard"

render_fn = page_map.get(current_page, page_home.render)
render_fn()
