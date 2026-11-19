"""
app.py – MoodMentor Streamlit application entry point.
Milestone 2: Deep Emotion Classification & Calming Workplace Wellness Platform.
"""

import streamlit as st

st.set_page_config(
    page_title="MoodMentor – AI Wellness Platform",
    page_icon="💬",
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

/* ── Column & Layout Resets ─────────────────────────────────────────────── */
[data-testid="stColumn"],
[data-testid="stColumn"] > div,
[data-testid="stColumn"] [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stColumn"] [data-testid="stVerticalBlock"] {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}

/* Nav Brand */
.nav-brand {
    font-size: 1.35rem;
    font-weight: 700;
    color: #0f172a !important;
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    height: 40px;
    margin: 0;
    padding: 0;
    line-height: 40px;
    white-space: nowrap;
}

/* Nav text links: Features, How It Works, Privacy, Dashboard */
div.st-key-nav_features button,
div.st-key-nav_how button,
div.st-key-nav_privacy button,
div.st-key-nav_dash_pub button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: #475569 !important;
    font-size: 0.90rem !important;
    font-weight: 500 !important;
    height: 38px !important;
    min-height: 38px !important;
    padding: 0 0.5rem !important;
    width: 100% !important;
    white-space: nowrap !important;
    border-radius: 6px !important;
}

div.st-key-nav_features button:hover,
div.st-key-nav_how button:hover,
div.st-key-nav_privacy button:hover,
div.st-key-nav_dash_pub button:hover {
    color: #0f172a !important;
    background: #f1f5f9 !important;
    border: none !important;
    box-shadow: none !important;
}

div.st-key-nav_features button *,
div.st-key-nav_how button *,
div.st-key-nav_privacy button *,
div.st-key-nav_dash_pub button * {
    color: inherit !important;
    -webkit-text-fill-color: inherit !important;
    font-size: 0.90rem !important;
    font-weight: 500 !important;
    white-space: nowrap !important;
}

/* Nav Sign In button: signature warm brown/plum #4a2545 */
div.st-key-nav_login button {
    background: #4a2545 !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
    box-shadow: 0 1px 3px rgba(74, 37, 69, 0.2) !important;
    white-space: nowrap !important;
    width: 100% !important;
    transition: all 0.15s ease-in-out !important;
}

div.st-key-nav_login button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
    color: #ffffff !important;
    box-shadow: 0 3px 10px rgba(74, 37, 69, 0.3) !important;
}

div.st-key-nav_login button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

/* Nav Get Started button: signature warm brown/plum #4a2545 */
div.st-key-nav_register button {
    background: #4a2545 !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
    box-shadow: 0 2px 8px rgba(74, 37, 69, 0.25) !important;
    white-space: nowrap !important;
    width: 100% !important;
    transition: all 0.15s ease-in-out !important;
}

div.st-key-nav_register button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
    box-shadow: 0 4px 14px rgba(74, 37, 69, 0.35) !important;
    transform: translateY(-1px) !important;
}

div.st-key-nav_register button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

/* ── Authenticated Nav Buttons (Default / Inactive) ───────────────────────── */
div[class*="st-key-nav_"] button {
    background: #ffffff !important;
    border: 1.5px solid #eae5ef !important;
    border-radius: 8px !important;
    color: #475569 !important;
    -webkit-text-fill-color: #475569 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
    width: 100% !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02) !important;
    transition: all 0.15s ease-in-out !important;
}

div[class*="st-key-nav_"] button:hover {
    background: #fbf9fc !important;
    border-color: #dcd5e2 !important;
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
}

div[class*="st-key-nav_"] button * {
    color: #475569 !important;
    -webkit-text-fill-color: #475569 !important;
}

div[class*="st-key-nav_"] button:hover * {
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
}

/* Active Nav Button (kind="primary") */
div[class*="st-key-nav_"] button[kind="primary"] {
    background: #4a2545 !important;
    border: 1.5px solid #4a2545 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(74, 37, 69, 0.25) !important;
}

div[class*="st-key-nav_"] button[kind="primary"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* ── Standard Buttons & Form Submit Buttons for Other App Content ─────────── */
div[data-testid="stButton"]:not([class*="st-key-nav_"]):not([class*="st-key-login_"]):not([class*="st-key-register_"]) button,
div[data-testid="stFormSubmitButton"] button {
    background: #4a2545 !important;
    color: #ffffff !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    min-height: 40px !important;
    height: 40px !important;
    padding: 0.35rem 0.75rem !important;
    font-size: 0.90rem !important;
    font-weight: 600 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    white-space: nowrap !important;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.2) !important;
    width: 100% !important;
    transition: all 0.15s ease-in-out !important;
}

div[data-testid="stButton"]:not([class*="st-key-nav_"]):not([class*="st-key-login_"]):not([class*="st-key-register_"]) button:hover,
div[data-testid="stFormSubmitButton"] button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
    box-shadow: 0 4px 12px rgba(74, 37, 69, 0.3) !important;
}

div[data-testid="stButton"]:not([class*="st-key-nav_"]):not([class*="st-key-login_"]):not([class*="st-key-register_"]) button *,
div[data-testid="stFormSubmitButton"] button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 0.90rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

/* ── File Uploader Dropzone (Clean Light Theme, No Dark Box) ──────────────── */
div[data-testid="stFileUploader"] {
    background-color: transparent !important;
}

div[data-testid="stFileUploader"] section {
    background-color: #ffffff !important;
    border: 2px dashed #dcd5e2 !important;
    border-radius: 12px !important;
    padding: 1.6rem 1rem !important;
    text-align: center !important;
    box-shadow: 0 1px 4px rgba(74, 37, 69, 0.02) !important;
    transition: border-color 0.15s ease, background-color 0.15s ease !important;
}

div[data-testid="stFileUploader"] section:hover {
    border-color: #4a2545 !important;
    background-color: #fdfcfe !important;
}

div[data-testid="stFileUploader"] section * {
    color: #334155 !important;
    -webkit-text-fill-color: #334155 !important;
}

div[data-testid="stFileUploader"] section small,
div[data-testid="stFileUploader"] section span {
    color: #64748b !important;
    -webkit-text-fill-color: #64748b !important;
}

div[data-testid="stFileUploader"] section svg {
    fill: #4a2545 !important;
    stroke: #4a2545 !important;
}

div[data-testid="stFileUploader"] section button {
    background: #4a2545 !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.2) !important;
}

div[data-testid="stFileUploader"] section button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
}

div[data-testid="stFileUploader"] section button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Inputs & Form Elements */
div[data-baseweb="input"],
div[data-baseweb="textarea"] {
    background-color: #ffffff !important;
    border: 1.5px solid #dcd5e2 !important;
    border-radius: 8px !important;
    transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out;
    overflow: hidden !important;
}

div[data-baseweb="input"]:focus-within,
div[data-baseweb="textarea"]:focus-within {
    border-color: #4a2545 !important;
    box-shadow: 0 0 0 2px rgba(74, 37, 69, 0.15) !important;
}

/* Inner base-input wrapper MUST be transparent and borderless to prevent double-border bugs */
div[data-baseweb="base-input"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
}

.stTextInput input,
.stTextArea textarea,
input, textarea {
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
    background-color: transparent !important;
    caret-color: #4a2545 !important;
    font-size: 0.95rem !important;
}

/* Password eye toggle button inside input */
div[data-baseweb="input"] button,
div[data-baseweb="input"] [role="button"],
div[data-baseweb="input"] > div:last-child {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    color: #64748b !important;
}

div[data-baseweb="input"] button:hover {
    background: transparent !important;
    color: #4a2545 !important;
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

/* Recommendation Cards (Milestone 3) */
.recommendation-card {
    background: #ffffff;
    border: 1px solid #eae5ef;
    border-radius: 12px;
    padding: 1.25rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.04);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.recommendation-card:hover {
    border-color: #d8cfe2;
    box-shadow: 0 4px 12px rgba(74, 37, 69, 0.07);
}

.rec-category-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    background-color: #f3edf7;
    color: #4a2545;
    border: 1px solid #dfd3e7;
    margin-bottom: 8px;
}

.action-callout {
    background-color: #faf7fc;
    border-left: 3.5px solid #4a2545;
    padding: 0.65rem 0.95rem;
    border-radius: 0 8px 8px 0;
    margin: 0.75rem 0;
    font-size: 0.90rem;
    color: #2b2d42;
    font-weight: 500;
}

.status-badge-accepted {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    background-color: #eef7ed;
    color: #2d6a4f;
    border: 1px solid #c7e9c0;
}

.status-badge-rejected {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    background-color: #f3f4f6;
    color: #6b7280;
    border: 1px solid #e5e7eb;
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
                """<div class='nav-brand'>
                    <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:#4a2545; border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(74,37,69,0.25);'>💬</span>
                    Mood<span style='color:#c06c84; font-weight:800;'>Mentor</span>
                </div>""",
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
        cols = st.columns([3.0, 1.0, 1.25, 0.95, 1.05, 1.15, 1.25], vertical_alignment="center")
        with cols[0]:
            st.markdown(
                """<div class='nav-brand'>
                    <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:#4a2545; border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(74,37,69,0.25);'>💬</span>
                    Mood<span style='color:#c06c84; font-weight:800;'>Mentor</span>
                </div>""",
                unsafe_allow_html=True,
            )
        if cols[1].button("Features", key="nav_features"):
            go("home")
        if cols[2].button("How It Works", key="nav_how"):
            go("home")
        if cols[3].button("Privacy", key="nav_privacy"):
            go("home")
        if cols[4].button("Dashboard", key="nav_dash_pub"):
            go("login")
        if cols[5].button("→ Sign In", key="nav_login"):
            go("login")
        if cols[6].button("Get Started", key="nav_register"):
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
