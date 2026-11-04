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
    background-color: #f8fafc !important;
    color: #0f172a !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    z-index: 1 !important;
}

.block-container {
    max-width: 95% !important;
    width: 95% !important;
    padding-top: 1.8rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    margin: 0 auto !important;
}

/* Typography - target content containers without polluting buttons or badges */
h1, h2, h3, h4, h5, h6 {
    color: #4a2545 !important;
    letter-spacing: -0.015em;
}

.stMarkdown, .stText, p, label {
    color: #2b2d42;
}

/* Nav Brand */
.nav-brand {
    font-size: 1.45rem;
    font-weight: 800;
    color: #4a2545 !important;
    letter-spacing: -0.025em;
    display: flex;
    align-items: center;
    height: 42px;
    margin: 0;
    padding: 0;
    line-height: 42px;
    white-space: nowrap;
}

/* ── ALL BUTTONS & BOXES (Text color & alignment fix) ───────────────────────── */
div[data-testid="stButton"] button:not([kind="tertiary"]),
.stButton > button:not([kind="tertiary"]),
div[data-testid="stFormSubmitButton"] button {
    background-color: #4a2545 !important;
    color: #ffffff !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    min-height: 42px !important;
    height: 42px !important;
    max-height: 42px !important;
    padding: 0.35rem 0.65rem !important;
    font-size: 0.90rem !important;
    font-weight: 600 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    white-space: nowrap !important;
    cursor: pointer !important;
    transition: all 0.15s ease-in-out !important;
    box-shadow: 0 1px 3px rgba(74, 37, 69, 0.15) !important;
    width: 100% !important;
}

/* Force inner elements of standard buttons to pure crisp white text */
div[data-testid="stButton"] button:not([kind="tertiary"]) *,
div[data-testid="stButton"] button:not([kind="tertiary"]) p,
div[data-testid="stButton"] button:not([kind="tertiary"]) span,
div[data-testid="stButton"] button:not([kind="tertiary"]) div,
.stButton > button:not([kind="tertiary"]) *,
.stButton > button:not([kind="tertiary"]) p,
.stButton > button:not([kind="tertiary"]) span,
.stButton > button:not([kind="tertiary"]) div,
div[data-testid="stFormSubmitButton"] button *,
div[data-testid="stFormSubmitButton"] button p,
div[data-testid="stFormSubmitButton"] button span,
div[data-testid="stFormSubmitButton"] button div {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    white-space: nowrap !important;
    line-height: 1 !important;
    margin: 0 !important;
    padding: 0 !important;
    font-weight: 600 !important;
    font-size: 0.90rem !important;
}

/* Hover state */
div[data-testid="stButton"] button:not([kind="tertiary"]):hover,
.stButton > button:not([kind="tertiary"]):hover,
div[data-testid="stFormSubmitButton"] button:hover {
    background-color: #63325c !important;
    border-color: #63325c !important;
    box-shadow: 0 3px 8px rgba(74, 37, 69, 0.25) !important;
}

div[data-testid="stButton"] button:not([kind="tertiary"]):hover *,
.stButton > button:not([kind="tertiary"]):hover *,
div[data-testid="stFormSubmitButton"] button:hover * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Tertiary Link Buttons (Clean inline link style) */
div[data-testid="stButton"] button[kind="tertiary"],
.stButton > button[kind="tertiary"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    min-height: auto !important;
    height: auto !important;
    max-height: none !important;
    width: auto !important;
    color: #4f46e5 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    cursor: pointer !important;
}

div[data-testid="stButton"] button[kind="tertiary"] *,
div[data-testid="stButton"] button[kind="tertiary"] p,
div[data-testid="stButton"] button[kind="tertiary"] span {
    color: #4f46e5 !important;
    -webkit-text-fill-color: #4f46e5 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
}

div[data-testid="stButton"] button[kind="tertiary"]:hover,
.stButton > button[kind="tertiary"]:hover {
    background: transparent !important;
    box-shadow: none !important;
}

div[data-testid="stButton"] button[kind="tertiary"]:hover *,
div[data-testid="stButton"] button[kind="tertiary"]:hover p,
div[data-testid="stButton"] button[kind="tertiary"]:hover span {
    color: #3730a3 !important;
    -webkit-text-fill-color: #3730a3 !important;
    text-decoration: underline !important;
}

/* Active Nav Button Highlight */
div[data-testid="stButton"] button[kind="primary"],
.stButton > button[kind="primary"] {
    background-color: #3b1738 !important;
    border: 2px solid #c06c84 !important;
    box-shadow: 0 0 8px rgba(192, 108, 132, 0.35) !important;
}

/* Inputs & Form Elements */
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-baseweb="textarea"] {
    background-color: #ffffff !important;
    border: 1.5px solid #dcd5e2 !important;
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
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
    background-color: #ffffff !important;
    caret-color: #4a2545 !important;
    font-size: 0.95rem !important;
}

input::placeholder, textarea::placeholder {
    color: #8c8fa1 !important;
    -webkit-text-fill-color: #8c8fa1 !important;
    opacity: 1 !important;
}

/* Tabs styling */
div[data-baseweb="tab-list"] {
    gap: 8px !important;
    border-bottom: 2px solid #e8e2dc !important;
    margin-bottom: 1.25rem !important;
}

div[data-baseweb="tab-list"] button[role="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2.5px solid transparent !important;
    border-radius: 0 !important;
    padding: 0.5rem 1rem !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    color: #5a5f73 !important;
    box-shadow: none !important;
    height: auto !important;
    min-height: auto !important;
    max-height: none !important;
}

div[data-baseweb="tab-list"] button[role="tab"] * {
    color: #5a5f73 !important;
    -webkit-text-fill-color: #5a5f73 !important;
}

div[data-baseweb="tab-list"] button[aria-selected="true"] {
    border-bottom: 2.5px solid #c06c84 !important;
    color: #4a2545 !important;
}

div[data-baseweb="tab-list"] button[aria-selected="true"] * {
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
}

/* ── Streamlit Metric Visibility Fix ─────────────────────────────────────── */
div[data-testid="stMetric"] {
    background-color: #ffffff !important;
    border: 1px solid #ebe5df !important;
    border-radius: 8px !important;
    padding: 0.65rem 0.85rem !important;
    box-shadow: 0 1px 3px rgba(74, 37, 69, 0.03) !important;
}

div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] *,
div[data-testid="stMetricLabel"] p {
    color: #6b7280 !important;
    -webkit-text-fill-color: #6b7280 !important;
    font-size: 0.80rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] *,
div[data-testid="stMetricValue"] div {
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
    font-size: 1.55rem !important;
    font-weight: 800 !important;
}

/* ── Streamlit Progress Bar Track (Warm soothing lilac, no pitch black) ────── */
div[data-testid="stProgress"] > div > div,
div[data-testid="stProgress"] > div,
.stProgress > div > div > div {
    background-color: #ede7f1 !important;
    border-radius: 6px !important;
    height: 9px !important;
}

div[data-testid="stProgress"] > div > div > div > div,
.stProgress > div > div > div > div {
    background-color: #c06c84 !important;
    border-radius: 6px !important;
    height: 9px !important;
}

/* ── Code Blocks (Clean soft background, no hacker black boxes) ───────────── */
code {
    background-color: #f6f2f8 !important;
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
    border: 1px solid #e2d8e6 !important;
    border-radius: 4px !important;
    padding: 2px 7px !important;
    font-family: inherit !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
}

/* Expander & Card Styles */
div[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #ebe5df !important;
    border-radius: 10px !important;
    margin-bottom: 0.85rem !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02) !important;
}

div[data-testid="stExpander"] summary {
    color: #4a2545 !important;
    font-weight: 600 !important;
}

div[data-testid="stExpander"] summary * {
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
}

/* Dividers */
hr {
    border: none;
    border-top: 1px solid #e8e2dc;
    margin: 1.25rem 0;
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
    color: #6b7280 !important;
    font-weight: 600;
}

.stat-value {
    font-size: 1.85rem;
    font-weight: 700;
    color: #4a2545 !important;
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

.quote-card {
    background-color: #fdfcfe;
    border: 1px solid #ebe5df;
    border-left: 4px solid #c06c84;
    border-radius: 4px 8px 8px 4px;
    padding: 0.85rem 1.15rem;
    font-style: italic;
    color: #2b2d42;
    font-size: 0.95rem;
    line-height: 1.5;
    margin: 0.4rem 0 1rem 0;
}

.baseline-card {
    background: #ffffff;
    border: 1px solid #ebe5df;
    border-radius: 10px;
    padding: 1.1rem;
    box-shadow: 0 1px 3px rgba(74, 37, 69, 0.03);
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
    color: #ffffff !important;
    font-size: 1.35rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
}


.hero-card {
    text-align: center;
    padding: 3.25rem 2.5rem 2.5rem 2.5rem;
    background: linear-gradient(180deg, #ffffff 0%, #fbf9fc 100%);
    border: 1px solid #ebe5df;
    border-radius: 18px;
    margin-bottom: 2rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.02);
    width: 100%;
}

.hero-title {
    font-size: 2.85rem !important;
    font-weight: 800 !important;
    color: #4a2545 !important;
    letter-spacing: -0.025em !important;
    margin: 0 0 1rem 0 !important;
    line-height: 1.2 !important;
}

.hero-sub {
    font-size: 1.18rem !important;
    color: #4a4e69 !important;
    max-width: 840px !important;
    margin: 0 auto !important;
    line-height: 1.65 !important;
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
    color: #4a2545 !important;
    margin-bottom: 0.35rem;
}

.feature-desc {
    font-size: 0.9rem;
    color: #5a5f73 !important;
    line-height: 1.5;
}

/* ── Emotion Pills ────────────────────────────────────────────────────────── */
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
    background-color: #eef7ed !important;
    color: #2d6a4f !important;
    border: 1px solid #c7e9c0 !important;
}
.emotion-joy * {
    color: #2d6a4f !important;
    -webkit-text-fill-color: #2d6a4f !important;
}

.emotion-sadness {
    background-color: #ebf3fa !important;
    color: #1d4e89 !important;
    border: 1px solid #c5dbee !important;
}
.emotion-sadness * {
    color: #1d4e89 !important;
    -webkit-text-fill-color: #1d4e89 !important;
}

.emotion-anger {
    background-color: #fdf0f0 !important;
    color: #b91c1c !important;
    border: 1px solid #f8c8c8 !important;
}
.emotion-anger * {
    color: #b91c1c !important;
    -webkit-text-fill-color: #b91c1c !important;
}

.emotion-fear {
    background-color: #f5eefb !important;
    color: #6930c3 !important;
    border: 1px solid #dfc6f8 !important;
}
.emotion-fear * {
    color: #6930c3 !important;
    -webkit-text-fill-color: #6930c3 !important;
}

.emotion-surprise {
    background-color: #fff8ec !important;
    color: #b45309 !important;
    border: 1px solid #fed7aa !important;
}
.emotion-surprise * {
    color: #b45309 !important;
    -webkit-text-fill-color: #b45309 !important;
}

.emotion-neutral {
    background-color: #f3f4f6 !important;
    color: #4b5563 !important;
    border: 1px solid #e5e7eb !important;
}
.emotion-neutral * {
    color: #4b5563 !important;
    -webkit-text-fill-color: #4b5563 !important;
}

/* ── Sentiment Pills ──────────────────────────────────────────────────────── */
.sentiment-pill {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 12px;
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: capitalize;
}

.sentiment-positive {
    background-color: #eef7ed !important;
    color: #2d6a4f !important;
    border: 1px solid #c7e9c0 !important;
}
.sentiment-positive * {
    color: #2d6a4f !important;
    -webkit-text-fill-color: #2d6a4f !important;
}

.sentiment-negative {
    background-color: #fdf0f0 !important;
    color: #b91c1c !important;
    border: 1px solid #f8c8c8 !important;
}
.sentiment-negative * {
    color: #b91c1c !important;
    -webkit-text-fill-color: #b91c1c !important;
}

.sentiment-neutral {
    background-color: #f3f4f6 !important;
    color: #4b5563 !important;
    border: 1px solid #e5e7eb !important;
}
.sentiment-neutral * {
    color: #4b5563 !important;
    -webkit-text-fill-color: #4b5563 !important;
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


# ── Navigation Bar (Proper alignment & uniform button boxes) ──────────────────
def nav_bar() -> None:
    curr = st.session_state.page
    if st.session_state.token:
        # Well-balanced columns with vertical_alignment='center'
        cols = st.columns([2.0, 1.25, 1.2, 1.15, 1.15, 1.05], vertical_alignment="center")
        with cols[0]:
            st.markdown(
                "<div class='nav-brand'>💙 MoodMentor</div>",
                unsafe_allow_html=True,
            )
        if cols[1].button("Dashboard", key="nav_dash", use_container_width=True, type="primary" if curr == "dashboard" else "secondary"):
            go("dashboard")
        if cols[2].button("Analysis", key="nav_analysis", use_container_width=True, type="primary" if curr == "analysis" else "secondary"):
            go("analysis")
        if cols[3].button("History", key="nav_history", use_container_width=True, type="primary" if curr == "history" else "secondary"):
            go("history")
        if cols[4].button("Profile", key="nav_profile", use_container_width=True, type="primary" if curr == "profile" else "secondary"):
            go("profile")
        if cols[5].button("Logout", key="nav_logout", use_container_width=True, type="secondary"):
            st.session_state.token = None
            st.session_state.user = None
            go("home")
    else:
        cols = st.columns([3.2, 0.9, 1.15, 0.85, 1.0, 1.1, 1.25], vertical_alignment="center")
        with cols[0]:
            st.markdown(
                """<div class='nav-brand'>
                    <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:linear-gradient(135deg, #6366f1, #4f46e5); border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(99,102,241,0.3);'>💙</span>
                    MoodMentor
                </div>""",
                unsafe_allow_html=True,
            )
        if cols[1].button("Features", key="nav_features", type="tertiary"):
            go("home")
        if cols[2].button("How It Works", key="nav_how", type="tertiary"):
            go("home")
        if cols[3].button("Privacy", key="nav_privacy", type="tertiary"):
            go("home")
        if cols[4].button("Dashboard", key="nav_dash_pub", type="tertiary"):
            go("login")
        if cols[5].button("→ Sign In", key="nav_login", use_container_width=True, type="primary" if curr == "login" else "secondary"):
            go("login")
        if cols[6].button("Get Started", key="nav_register", use_container_width=True, type="primary" if curr == "register" else "secondary"):
            go("register")
    st.markdown("<hr style='margin: 1.0rem 0 1.5rem 0;'>", unsafe_allow_html=True)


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
