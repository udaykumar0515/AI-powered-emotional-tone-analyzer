"""
app.py – MoodMentor Streamlit application entry point.
AI-Powered Emotional Tone Analyzer & Calming Workplace Wellness Platform.
Includes Dark Mode support and comprehensive navigation.
"""

import streamlit as st

st.set_page_config(
    page_title="MoodMentor – AI Wellness Platform",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Session State Defaults ────────────────────────────────────────────────────
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "home_section" not in st.session_state:
    st.session_state.home_section = "all"
if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "home"

is_dark = bool(st.session_state.dark_mode)

# ── Dynamic Theme Palette Configuration ───────────────────────────────────────
if is_dark:
    # Rich Charcoal, Velvet Obsidian & Warm Plum Accents
    bg_main = "#121019"
    bg_surface = "#1c1827"
    bg_surface_subtle = "#221d30"
    bg_surface_alt = "#181422"
    border_color = "#362e45"
    border_focus = "#c06c84"
    text_primary = "#f3ecf6"
    text_secondary = "#a098ad"
    text_muted = "#776d85"
    brand_heading = "#f5e6f3"
    brand_primary = "#7e3b75"
    brand_primary_hover = "#96478c"
    nav_btn_bg = "#1c1827"
    nav_btn_border = "#362e45"
    nav_btn_text = "#cbd5e1"
    card_shadow = "0 4px 16px rgba(0, 0, 0, 0.45)"
else:
    # Calming Ivory, Soft Linen & Deep Plum Signature Palette
    bg_main = "#faf8f5"
    bg_surface = "#ffffff"
    bg_surface_subtle = "#f6f3f9"
    bg_surface_alt = "#faf7fc"
    border_color = "#eae5ef"
    border_focus = "#4a2545"
    text_primary = "#2b2d42"
    text_secondary = "#5a5f73"
    text_muted = "#8c8fa1"
    brand_heading = "#4a2545"
    brand_primary = "#4a2545"
    brand_primary_hover = "#63325c"
    nav_btn_bg = "#ffffff"
    nav_btn_border = "#eae5ef"
    nav_btn_text = "#4a2545"
    card_shadow = "0 2px 8px rgba(74, 37, 69, 0.04)"


# ── CSS Theme Injection ───────────────────────────────────────────────────────
theme_css = f"""
<style>
/* Global App Canvas */
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background-color: {bg_main} !important;
    color: {text_primary} !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}}

header[data-testid="stHeader"] {{
    background: transparent !important;
    z-index: 1 !important;
}}

.block-container {{
    max-width: 95% !important;
    width: 95% !important;
    padding-top: 1.6rem !important;
    padding-bottom: 4.0rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    margin: 0 auto !important;
}}

/* Typography */
h1, h2, h3, h4, h5, h6 {{
    color: {brand_heading} !important;
    letter-spacing: -0.015em;
}}

.stMarkdown, .stText, p, label, span {{
    color: {text_primary};
}}

[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *, [data-testid="stCaption"], small {{
    color: {text_secondary} !important;
    -webkit-text-fill-color: {text_secondary} !important;
}}

/* Layout Column Resets */
[data-testid="stColumn"],
[data-testid="stColumn"] > div,
[data-testid="stColumn"] [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stColumn"] [data-testid="stVerticalBlock"] {{
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}}

/* Nav Brand */
.nav-brand {{
    font-size: 1.35rem;
    font-weight: 700;
    color: {text_primary} !important;
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    height: 40px;
    margin: 0;
    padding: 0;
    line-height: 40px;
    white-space: nowrap;
}}

/* ── UI Surfaces & Cards ─────────────────────────────────────────────────── */
.welcome-card {{
    background: {bg_surface_subtle};
    border: 1px solid {border_color};
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: {card_shadow};
}}

.stat-card {{
    background: {bg_surface};
    border: 1px solid {border_color};
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    box-shadow: {card_shadow};
}}

.stat-title {{
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: {text_muted} !important;
    -webkit-text-fill-color: {text_muted} !important;
    font-weight: 600;
}}

.stat-value {{
    font-size: 1.85rem;
    font-weight: 700;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    margin-top: 4px;
}}

.hero-card {{
    text-align: center;
    padding: 3.25rem 2.5rem 2.5rem 2.5rem;
    background: {'linear-gradient(180deg, #1c1827 0%, #161220 100%)' if is_dark else 'linear-gradient(180deg, #ffffff 0%, #fbf9fc 100%)'};
    border: 1px solid {border_color};
    border-radius: 18px;
    margin-bottom: 1.5rem;
    box-shadow: {card_shadow};
    width: 100%;
}}

.hero-title {{
    font-size: 2.75rem !important;
    font-weight: 800 !important;
    color: {brand_heading} !important;
    letter-spacing: -0.025em !important;
    margin: 0 0 1rem 0 !important;
    line-height: 1.2 !important;
}}

.hero-sub {{
    font-size: 1.15rem !important;
    color: {text_secondary} !important;
    max-width: 840px !important;
    margin: 0 auto !important;
    line-height: 1.65 !important;
}}

.feature-box {{
    background: {bg_surface};
    border: 1px solid {border_color};
    border-radius: 12px;
    padding: 1.35rem;
    margin-bottom: 1rem;
    box-shadow: {card_shadow};
}}

.feature-icon {{
    font-size: 1.6rem;
    margin-bottom: 0.5rem;
}}

.feature-title {{
    font-size: 1.08rem;
    font-weight: 700;
    color: {brand_heading} !important;
    margin-bottom: 0.4rem;
}}

.feature-desc {{
    font-size: 0.90rem;
    color: {text_secondary} !important;
    line-height: 1.55;
}}

.recommendation-card {{
    background: {bg_surface};
    border: 1px solid {border_color};
    border-radius: 12px;
    padding: 1.25rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: {card_shadow};
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}}

.rec-category-badge {{
    display: inline-block;
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    background-color: {'#2b1f36' if is_dark else '#f3edf7'};
    color: {'#e2b4d8' if is_dark else '#4a2545'};
    border: 1px solid {'#4a345e' if is_dark else '#dfd3e7'};
    margin-bottom: 8px;
}}

.action-callout {{
    background-color: {bg_surface_alt};
    border-left: 3.5px solid {brand_primary};
    padding: 0.65rem 0.95rem;
    border-radius: 0 8px 8px 0;
    margin: 0.75rem 0;
    font-size: 0.90rem;
    color: {text_primary};
    font-weight: 500;
}}

.quote-card {{
    background-color: {bg_surface_alt};
    border: 1px solid {border_color};
    border-left: 4px solid #c06c84;
    border-radius: 4px 8px 8px 4px;
    padding: 0.85rem 1.15rem;
    font-style: italic;
    color: {text_primary};
    font-size: 0.95rem;
    line-height: 1.5;
    margin: 0.4rem 0 1rem 0;
}}

.baseline-card {{
    background: {bg_surface};
    border: 1px solid {border_color};
    border-radius: 10px;
    padding: 1.1rem;
    box-shadow: {card_shadow};
}}

.history-item-card {{
    background: {bg_surface};
    border: 1px solid {border_color};
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    box-shadow: {card_shadow};
}}

.empty-card {{
    background: {bg_surface};
    border: 1px dashed {border_color};
    border-radius: 12px;
    padding: 2.2rem 1.5rem;
    text-align: center;
    margin: 1rem 0;
}}

/* ── Form Inputs & Textareas ─────────────────────────────────────────────── */
div[data-baseweb="input"],
div[data-baseweb="textarea"] {{
    background-color: {bg_surface} !important;
    border: 1.5px solid {border_color} !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}}

div[data-baseweb="input"]:focus-within,
div[data-baseweb="textarea"]:focus-within {{
    border-color: {border_focus} !important;
    box-shadow: 0 0 0 2px rgba(192, 108, 132, 0.2) !important;
}}

div[data-baseweb="base-input"] {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
}}

.stTextInput input,
.stTextArea textarea,
input, textarea {{
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
    background-color: transparent !important;
    caret-color: {brand_heading} !important;
    font-size: 0.95rem !important;
}}

input::placeholder, textarea::placeholder {{
    color: {text_muted} !important;
    -webkit-text-fill-color: {text_muted} !important;
}}

div[data-baseweb="input"] button,
div[data-baseweb="input"] [role="button"],
div[data-baseweb="input"] > div:last-child {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    color: {text_muted} !important;
}}

/* Number Input Steppers (- / +) */
[data-testid="stNumberInputContainer"] {{
    background-color: {bg_surface} !important;
    border: 1.5px solid {border_color} !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}}

[data-testid="stNumberInputStepDown"],
[data-testid="stNumberInputStepUp"] {{
    background-color: {bg_surface_subtle} !important;
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
    border-left: 1px solid {border_color} !important;
}}

[data-testid="stNumberInputStepDown"]:hover,
[data-testid="stNumberInputStepUp"]:hover {{
    background-color: {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

[data-testid="stNumberInputStepDown"] svg,
[data-testid="stNumberInputStepUp"] svg {{
    fill: currentColor !important;
}}

/* Selectbox & Dropdown Menus */
div[data-baseweb="select"] > div {{
    background-color: {bg_surface} !important;
    border: 1.5px solid {border_color} !important;
    border-radius: 8px !important;
    color: {text_primary} !important;
}}

div[data-baseweb="select"] > div:hover,
div[data-baseweb="select"] > div:focus-within {{
    border-color: {border_focus} !important;
}}

div[data-baseweb="select"] span,
div[data-baseweb="select"] input,
div[data-baseweb="select"] div {{
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
}}

div[data-baseweb="select"] svg {{
    fill: {text_secondary} !important;
    color: {text_secondary} !important;
}}

div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
ul[data-baseweb="menu"] {{
    background-color: {bg_surface} !important;
    border: 1px solid {border_color} !important;
    color: {text_primary} !important;
}}

ul[data-baseweb="menu"] li[role="option"] {{
    background-color: {bg_surface} !important;
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
}}

ul[data-baseweb="menu"] li[role="option"]:hover,
ul[data-baseweb="menu"] li[role="option"][aria-selected="true"] {{
    background-color: {bg_surface_subtle} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

/* Expanders */
[data-testid="stExpander"] {{
    background-color: {bg_surface} !important;
    border: 1px solid {border_color} !important;
    border-radius: 10px !important;
}}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {{
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
}}

/* Metrics & Checkboxes */
[data-testid="stMetric"] {{
    background: {bg_surface} !important;
    border: 1px solid {border_color} !important;
    border-radius: 10px !important;
    padding: 0.9rem 1.1rem !important;
    box-shadow: {card_shadow} !important;
}}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] * {{
    color: {text_muted} !important;
    -webkit-text-fill-color: {text_muted} !important;
    font-weight: 600 !important;
}}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    font-weight: 700 !important;
}}

[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] label *,
[data-testid="stRadio"] label,
[data-testid="stRadio"] label * {{
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
}}

/* ── File Uploader Dropzone ───────────────────────────────────────────────── */
div[data-testid="stFileUploader"] {{
    background-color: transparent !important;
}}

div[data-testid="stFileUploader"] section {{
    background-color: {bg_surface} !important;
    border: 2px dashed {border_color} !important;
    border-radius: 12px !important;
    padding: 1.6rem 1rem !important;
    text-align: center !important;
    box-shadow: {card_shadow} !important;
}}

div[data-testid="stFileUploader"] section:hover {{
    border-color: {border_focus} !important;
}}

div[data-testid="stFileUploader"] section * {{
    color: {text_primary} !important;
    -webkit-text-fill-color: {text_primary} !important;
}}

div[data-testid="stFileUploader"] section button {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
}}

div[data-testid="stFileUploader"] section button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

/* ── Button Typography & Foundation ───────────────────────────────────────── */
div[data-testid="stButton"] button,
div[data-testid="stFormSubmitButton"] button,
div[data-testid="stDownloadButton"] button {{
    border-radius: 8px;
    min-height: 40px;
    height: 40px;
    padding: 0.35rem 0.85rem;
    font-size: 0.90rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    white-space: nowrap;
    width: 100%;
    transition: all 0.15s ease-in-out;
}}

/* Download Buttons (CSV / PDF Reports) */
div[data-testid="stDownloadButton"] button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {brand_primary} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    box-shadow: {card_shadow} !important;
}}

div[data-testid="stDownloadButton"] button * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div[data-testid="stDownloadButton"] button:hover {{
    background: {brand_primary} !important;
    border-color: {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div[data-testid="stDownloadButton"] button:hover * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

/* Primary Buttons (Filled Brand) */
div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stFormSubmitButton"] button {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div[data-testid="stButton"] button[kind="primary"] *,
div[data-testid="stFormSubmitButton"] button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div[data-testid="stButton"] button[kind="primary"]:hover,
div[data-testid="stFormSubmitButton"] button:hover {{
    background: {brand_primary_hover} !important;
    border-color: {brand_primary_hover} !important;
}}

/* Secondary Buttons (Outlined / Surface) */
div[data-testid="stButton"] button[kind="secondary"],
div[data-testid="stButton"] button:not([kind="primary"]) {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {border_color} !important;
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
}}

div[data-testid="stButton"] button[kind="secondary"] *,
div[data-testid="stButton"] button:not([kind="primary"]) * {{
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
}}

div[data-testid="stButton"] button[kind="secondary"]:hover,
div[data-testid="stButton"] button:not([kind="primary"]):hover {{
    background: {bg_surface_alt} !important;
    border-color: {border_focus} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div[data-testid="stButton"] button[kind="secondary"]:hover *,
div[data-testid="stButton"] button:not([kind="primary"]):hover * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

/* ── Public & Authenticated Navigation Bar (Targeted Specificity) ────────── */
div.st-key-nav_home button,
div.st-key-nav_features button,
div.st-key-nav_how button,
div.st-key-nav_privacy button,
div.st-key-nav_dash_pub button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {nav_btn_border} !important;
    border-radius: 8px !important;
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02) !important;
}}

div.st-key-nav_home button *,
div.st-key-nav_features button *,
div.st-key-nav_how button *,
div.st-key-nav_privacy button *,
div.st-key-nav_dash_pub button * {{
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
}}

div.st-key-nav_home button:hover,
div.st-key-nav_features button:hover,
div.st-key-nav_how button:hover,
div.st-key-nav_privacy button:hover,
div.st-key-nav_dash_pub button:hover {{
    background: {bg_surface_alt} !important;
    border-color: {border_focus} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_home button:hover *,
div.st-key-nav_features button:hover *,
div.st-key-nav_how button:hover *,
div.st-key-nav_privacy button:hover *,
div.st-key-nav_dash_pub button:hover * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_home button[kind="primary"],
div.st-key-nav_features button[kind="primary"],
div.st-key-nav_how button[kind="primary"],
div.st-key-nav_privacy button[kind="primary"] {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_home button[kind="primary"] *,
div.st-key-nav_features button[kind="primary"] *,
div.st-key-nav_how button[kind="primary"] *,
div.st-key-nav_privacy button[kind="primary"] * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_login button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {brand_primary} !important;
    border-radius: 8px !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
}}

div.st-key-nav_login button * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_login button:hover {{
    background: {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_login button:hover * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_register button {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
}}

div.st-key-nav_register button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_register button:hover {{
    background: {brand_primary_hover} !important;
    border-color: {brand_primary_hover} !important;
}}

/* Authenticated Nav Items */
div.st-key-nav_dash button,
div.st-key-nav_analysis button,
div.st-key-nav_history button,
div.st-key-nav_profile button,
div.st-key-nav_adm_ov button,
div.st-key-nav_adm_fb button,
div.st-key-nav_adm_ua button,
div.st-key-nav_adm_mm button,
div.st-key-nav_adm_api button,
div.st-key-nav_logout button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {nav_btn_border} !important;
    border-radius: 8px !important;
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
}}

div.st-key-nav_dash button *,
div.st-key-nav_analysis button *,
div.st-key-nav_history button *,
div.st-key-nav_profile button *,
div.st-key-nav_adm_ov button *,
div.st-key-nav_adm_fb button *,
div.st-key-nav_adm_ua button *,
div.st-key-nav_adm_mm button *,
div.st-key-nav_adm_api button *,
div.st-key-nav_logout button * {{
    color: {nav_btn_text} !important;
    -webkit-text-fill-color: {nav_btn_text} !important;
}}

div.st-key-nav_dash button:hover,
div.st-key-nav_analysis button:hover,
div.st-key-nav_history button:hover,
div.st-key-nav_profile button:hover,
div.st-key-nav_adm_ov button:hover,
div.st-key-nav_adm_fb button:hover,
div.st-key-nav_adm_ua button:hover,
div.st-key-nav_adm_mm button:hover,
div.st-key-nav_adm_api button:hover,
div.st-key-nav_logout button:hover {{
    background: {bg_surface_alt} !important;
    border-color: {border_focus} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_dash button:hover *,
div.st-key-nav_analysis button:hover *,
div.st-key-nav_history button:hover *,
div.st-key-nav_profile button:hover *,
div.st-key-nav_adm_ov button:hover *,
div.st-key-nav_adm_fb button:hover *,
div.st-key-nav_adm_ua button:hover *,
div.st-key-nav_adm_mm button:hover *,
div.st-key-nav_adm_api button:hover *,
div.st-key-nav_logout button:hover * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_dash button[kind="primary"],
div.st-key-nav_analysis button[kind="primary"],
div.st-key-nav_history button[kind="primary"],
div.st-key-nav_profile button[kind="primary"],
div.st-key-nav_adm_ov button[kind="primary"],
div.st-key-nav_adm_fb button[kind="primary"],
div.st-key-nav_adm_ua button[kind="primary"],
div.st-key-nav_adm_mm button[kind="primary"],
div.st-key-nav_adm_api button[kind="primary"] {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-nav_dash button[kind="primary"] *,
div.st-key-nav_analysis button[kind="primary"] *,
div.st-key-nav_history button[kind="primary"] *,
div.st-key-nav_profile button[kind="primary"] *,
div.st-key-nav_adm_ov button[kind="primary"] *,
div.st-key-nav_adm_fb button[kind="primary"] *,
div.st-key-nav_adm_ua button[kind="primary"] *,
div.st-key-nav_adm_mm button[kind="primary"] *,
div.st-key-nav_adm_api button[kind="primary"] * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

/* Navbar Quick Mode Button */
div.st-key-nav_mode_toggle button,
div.st-key-nav_mode_toggle_auth button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {nav_btn_border} !important;
    border-radius: 8px !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    height: 38px !important;
    min-height: 38px !important;
}}

div.st-key-nav_mode_toggle button *,
div.st-key-nav_mode_toggle_auth button * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-nav_mode_toggle button:hover,
div.st-key-nav_mode_toggle_auth button:hover {{
    background: {bg_surface_alt} !important;
    border-color: {border_focus} !important;
}}

/* ── Section Quick Filter Tabs (Pills) ───────────────────────────────────── */
div.st-key-tab_sec_all button,
div.st-key-tab_sec_feat button,
div.st-key-tab_sec_how button,
div.st-key-tab_sec_priv button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {border_color} !important;
    border-radius: 9999px !important;
    color: {text_secondary} !important;
    -webkit-text-fill-color: {text_secondary} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    height: 38px !important;
    min-height: 38px !important;
}}

div.st-key-tab_sec_all button *,
div.st-key-tab_sec_feat button *,
div.st-key-tab_sec_how button *,
div.st-key-tab_sec_priv button * {{
    color: {text_secondary} !important;
    -webkit-text-fill-color: {text_secondary} !important;
}}

div.st-key-tab_sec_all button:hover,
div.st-key-tab_sec_feat button:hover,
div.st-key-tab_sec_how button:hover,
div.st-key-tab_sec_priv button:hover {{
    background: {bg_surface_alt} !important;
    border-color: {border_focus} !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-tab_sec_all button:hover *,
div.st-key-tab_sec_feat button:hover *,
div.st-key-tab_sec_how button:hover *,
div.st-key-tab_sec_priv button:hover * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-tab_sec_all button[kind="primary"],
div.st-key-tab_sec_feat button[kind="primary"],
div.st-key-tab_sec_how button[kind="primary"],
div.st-key-tab_sec_priv button[kind="primary"] {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-tab_sec_all button[kind="primary"] *,
div.st-key-tab_sec_feat button[kind="primary"] *,
div.st-key-tab_sec_how button[kind="primary"] *,
div.st-key-tab_sec_priv button[kind="primary"] * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

/* ── Hero Call-To-Action Buttons ─────────────────────────────────────────── */
div.st-key-hero_btn_register button {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    border-radius: 8px !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
    height: 40px !important;
}}

div.st-key-hero_btn_register button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-hero_btn_register button:hover {{
    background: {brand_primary_hover} !important;
    border-color: {brand_primary_hover} !important;
}}

div.st-key-hero_btn_login button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {brand_primary} !important;
    border-radius: 8px !important;
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
    font-weight: 600 !important;
    height: 40px !important;
}}

div.st-key-hero_btn_login button * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

div.st-key-hero_btn_login button:hover {{
    background: {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-hero_btn_login button:hover * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

/* Analysis & Recommendation Action Buttons */
div.st-key-btn_run_text_analysis button,
div.st-key-btn_run_file_analysis button,
div.st-key-adm_run_bench_btn button {{
    background: {brand_primary} !important;
    border: 1.5px solid {brand_primary} !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
    height: 42px !important;
}}

div.st-key-btn_run_text_analysis button *,
div.st-key-btn_run_file_analysis button *,
div.st-key-adm_run_bench_btn button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}}

div.st-key-btn_run_text_analysis button:hover,
div.st-key-btn_run_file_analysis button:hover,
div.st-key-adm_run_bench_btn button:hover {{
    background: {brand_primary_hover} !important;
    border-color: {brand_primary_hover} !important;
}}

div.st-key-btn_clear_analysis_results button {{
    background: {nav_btn_bg} !important;
    border: 1.5px solid {border_color} !important;
    color: {text_secondary} !important;
    -webkit-text-fill-color: {text_secondary} !important;
}}

div.st-key-btn_clear_analysis_results button * {{
    color: {text_secondary} !important;
    -webkit-text-fill-color: {text_secondary} !important;
}}

div[class*="st-key-btn_accept"] button {{
    background: {'#162e20' if is_dark else '#eef7ed'} !important;
    border: 1.5px solid {'#22543d' if is_dark else '#c7e9c0'} !important;
    color: {'#86efac' if is_dark else '#2d6a4f'} !important;
    -webkit-text-fill-color: {'#86efac' if is_dark else '#2d6a4f'} !important;
}}

div[class*="st-key-btn_accept"] button * {{
    color: {'#86efac' if is_dark else '#2d6a4f'} !important;
    -webkit-text-fill-color: {'#86efac' if is_dark else '#2d6a4f'} !important;
}}

div[class*="st-key-btn_reject"] button {{
    background: {'#211e29' if is_dark else '#f8f9fa'} !important;
    border: 1.5px solid {'#3b364a' if is_dark else '#e2e8f0'} !important;
    color: {'#94a3b8' if is_dark else '#64748b'} !important;
    -webkit-text-fill-color: {'#94a3b8' if is_dark else '#64748b'} !important;
}}

div[class*="st-key-btn_reject"] button *,
div[class*="st-key-btn_retry"] button * {{
    color: {'#cbd5e1' if is_dark else '#475569'} !important;
    -webkit-text-fill-color: {'#cbd5e1' if is_dark else '#475569'} !important;
}}

div[class*="st-key-btn_retry"] button {{
    background: {'#221d30' if is_dark else '#f6f3f9'} !important;
    border: 1.5px solid {'#4b3173' if is_dark else '#dfd3e7'} !important;
    color: {'#e9d5ff' if is_dark else '#4a2545'} !important;
    -webkit-text-fill-color: {'#e9d5ff' if is_dark else '#4a2545'} !important;
}}



/* ── Emotion Pills ────────────────────────────────────────────────────────── */
.emotion-pill {{
    display: inline-block;
    padding: 3px 12px;
    border-radius: 12px;
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: capitalize;
}}

.emotion-joy {{
    background-color: {'#162e20' if is_dark else '#eef7ed'} !important;
    color: {'#86efac' if is_dark else '#2d6a4f'} !important;
    border: 1px solid {'#22543d' if is_dark else '#c7e9c0'} !important;
}}
.emotion-sadness {{
    background-color: {'#17263c' if is_dark else '#ebf3fa'} !important;
    color: {'#93c5fd' if is_dark else '#2b6cb0'} !important;
    border: 1px solid {'#23436b' if is_dark else '#c5dbee'} !important;
}}
.emotion-anger {{
    background-color: {'#34191c' if is_dark else '#fdf0f0'} !important;
    color: {'#fca5a5' if is_dark else '#c53030'} !important;
    border: 1px solid {'#632626' if is_dark else '#f8c8c8'} !important;
}}
.emotion-fear {{
    background-color: {'#251b38' if is_dark else '#f5eefb'} !important;
    color: {'#d8b4fe' if is_dark else '#6b46c1'} !important;
    border: 1px solid {'#4b3173' if is_dark else '#dfc6f8'} !important;
}}
.emotion-surprise {{
    background-color: {'#312615' if is_dark else '#fff8ec'} !important;
    color: {'#fde047' if is_dark else '#d69e2e'} !important;
    border: 1px solid {'#5e491c' if is_dark else '#fed7aa'} !important;
}}
.emotion-neutral,
.emotion-calm {{
    background-color: {'#211e29' if is_dark else '#f3f4f6'} !important;
    color: {'#cbd5e1' if is_dark else '#4b5563'} !important;
    border: 1px solid {'#3b364a' if is_dark else '#e5e7eb'} !important;
}}

/* ── Sentiment Pills ──────────────────────────────────────────────────────── */
.sentiment-pill {{
    display: inline-block;
    padding: 3px 12px;
    border-radius: 12px;
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: capitalize;
}}

.sentiment-positive {{
    background-color: {'#162e20' if is_dark else '#eef7ed'} !important;
    color: {'#86efac' if is_dark else '#2d6a4f'} !important;
    border: 1px solid {'#22543d' if is_dark else '#c7e9c0'} !important;
}}
.sentiment-negative {{
    background-color: {'#34191c' if is_dark else '#fdf0f0'} !important;
    color: {'#fca5a5' if is_dark else '#b91c1c'} !important;
    border: 1px solid {'#632626' if is_dark else '#f8c8c8'} !important;
}}
.sentiment-neutral {{
    background-color: {'#211e29' if is_dark else '#f3f4f6'} !important;
    color: {'#cbd5e1' if is_dark else '#4b5563'} !important;
    border: 1px solid {'#3b364a' if is_dark else '#e5e7eb'} !important;
}}

/* Status Badges */
.status-badge-accepted {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    background-color: {'#162e20' if is_dark else '#eef7ed'} !important;
    color: {'#86efac' if is_dark else '#2d6a4f'} !important;
    border: 1px solid {'#22543d' if is_dark else '#c7e9c0'} !important;
}}

.status-badge-rejected {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    background-color: {'#211e29' if is_dark else '#f3f4f6'} !important;
    color: {'#94a3b8' if is_dark else '#6b7280'} !important;
    border: 1px solid {'#3b364a' if is_dark else '#e5e7eb'} !important;
}}

/* Tabs */
div[data-baseweb="tab-list"] {{
    gap: 8px !important;
    border-bottom: 2px solid {border_color} !important;
    margin-bottom: 1.25rem !important;
}}

div[data-baseweb="tab-list"] button[role="tab"] {{
    background: transparent !important;
    border: none !important;
    border-bottom: 2.5px solid transparent !important;
    color: {text_muted} !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
}}

div[data-baseweb="tab-list"] button[role="tab"] * {{
    color: {text_muted} !important;
    -webkit-text-fill-color: {text_muted} !important;
}}

div[data-baseweb="tab-list"] button[aria-selected="true"] {{
    border-bottom: 2.5px solid #c06c84 !important;
    color: {brand_heading} !important;
}}

div[data-baseweb="tab-list"] button[aria-selected="true"] * {{
    color: {brand_heading} !important;
    -webkit-text-fill-color: {brand_heading} !important;
}}

hr {{
    border: none;
    border-top: 1px solid {border_color};
    margin: 1.25rem 0;
}}
</style>
"""

st.markdown(theme_css, unsafe_allow_html=True)


# ── Navigation Router ─────────────────────────────────────────────────────────
def go(page: str) -> None:
    st.session_state.page = page
    st.rerun()


# ── Navigation Bar ────────────────────────────────────────────────────────────
def nav_bar() -> None:
    curr = st.session_state.page
    mode_btn_label = "Light" if is_dark else "Dark"

    if st.session_state.token:
        # Refresh user identity if session predates role field
        if not isinstance(st.session_state.user, dict) or "role" not in st.session_state.user:
            from frontend import api_client
            me_resp = api_client.get_me(st.session_state.token)
            if me_resp.get("status_code") == 200:
                st.session_state.user = me_resp.get("data", {})

        is_admin = (st.session_state.user or {}).get("role") == "admin"

        if is_admin:
            # Detached Administrator Governance Portal Navbar
            cols = st.columns([2.0, 1.05, 1.1, 1.25, 1.25, 1.35, 0.95, 0.85], vertical_alignment="center")
            with cols[0]:
                st.markdown(
                    f"""<div class='nav-brand'>
                        <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:{"#7e3b75" if is_dark else "#4a2545"}; border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(74,37,69,0.25);'>🛡️</span>
                        Mood<span style='color:#c06c84; font-weight:800;'>Mentor</span>
                        <span style='font-size:0.72rem; font-weight:700; margin-left:8px; padding:2px 8px; border-radius:9999px; background:{"#2b1f36" if is_dark else "#f3edf7"}; color:{"#e2b4d8" if is_dark else "#4a2545"};'>ADMIN</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
            if cols[1].button("Overview", key="nav_adm_ov", use_container_width=True, type="primary" if curr in ("admin_overview", "admin") else "secondary"):
                go("admin_overview")
            if cols[2].button("Feedback", key="nav_adm_fb", use_container_width=True, type="primary" if curr == "admin_feedback" else "secondary"):
                go("admin_feedback")
            if cols[3].button("Users & Audit", key="nav_adm_ua", use_container_width=True, type="primary" if curr == "admin_users" else "secondary"):
                go("admin_users")
            if cols[4].button("Model Metrics", key="nav_adm_mm", use_container_width=True, type="primary" if curr == "admin_model" else "secondary"):
                go("admin_model")
            if cols[5].button("API & Benchmark", key="nav_adm_api", use_container_width=True, type="primary" if curr == "admin_api" else "secondary"):
                go("admin_api")
            if cols[6].button("Logout", key="nav_logout", use_container_width=True, type="secondary"):
                st.session_state.token = None
                st.session_state.user = None
                go("home")
            if cols[7].button(mode_btn_label, key="nav_mode_toggle_auth", use_container_width=True):
                st.session_state.dark_mode = not st.session_state.dark_mode
                st.rerun()
        else:
            # Standard Member Workspace Navbar (Zero Admin Controls)
            cols = st.columns([2.4, 1.25, 1.2, 1.15, 1.15, 1.05, 0.95], vertical_alignment="center")
            with cols[0]:
                st.markdown(
                    f"""<div class='nav-brand'>
                        <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:{"#7e3b75" if is_dark else "#4a2545"}; border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(74,37,69,0.25);'>💬</span>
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
            if cols[6].button(mode_btn_label, key="nav_mode_toggle_auth", use_container_width=True):
                st.session_state.dark_mode = not st.session_state.dark_mode
                st.rerun()
    else:
        # Minimal Opening Navbar: Brand + Light/Dark Mode Toggle ONLY
        cols = st.columns([8.5, 1.05], vertical_alignment="center")
        with cols[0]:
            st.markdown(
                f"""<div class='nav-brand'>
                    <span style='display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; background:{"#7e3b75" if is_dark else "#4a2545"}; border-radius:7px; margin-right:8px; color:#ffffff; font-size:14px; box-shadow:0 2px 6px rgba(74,37,69,0.25);'>💬</span>
                    Mood<span style='color:#c06c84; font-weight:800;'>Mentor</span>
                </div>""",
                unsafe_allow_html=True,
            )
        if cols[1].button(mode_btn_label, key="nav_mode_toggle", use_container_width=True):
            st.session_state.dark_mode = not st.session_state.dark_mode
            st.rerun()

    st.markdown("<hr style='margin: 0.8rem 0 1.25rem 0;'>", unsafe_allow_html=True)


# ── Page Registration & Routing ───────────────────────────────────────────────
from frontend import (  # noqa: E402
    page_home,
    page_login,
    page_register,
    page_dashboard,
    page_analysis,
    page_history,
    page_profile,
    page_admin,
)

page_map = {
    "home": page_home.render,
    "login": page_login.render,
    "register": page_register.render,
    "dashboard": page_dashboard.render,
    "analysis": page_analysis.render,
    "history": page_history.render,
    "profile": page_profile.render,
    "admin": page_admin.render_overview,
    "admin_overview": page_admin.render_overview,
    "admin_feedback": page_admin.render_feedback,
    "admin_users": page_admin.render_users_audit,
    "admin_model": page_admin.render_model_metrics,
    "admin_api": page_admin.render_api_benchmark,
}

nav_bar()

# Enforce strict role-isolated routing
current_page = st.session_state.page
if st.session_state.token:
    is_admin = (st.session_state.user or {}).get("role") == "admin"
    if is_admin:
        if not current_page.startswith("admin"):
            current_page = "admin_overview"
            st.session_state.page = current_page
    else:
        if current_page in ("home", "login", "register") or current_page.startswith("admin"):
            current_page = "dashboard"
            st.session_state.page = current_page
else:
    if current_page not in ("home", "login", "register"):
        current_page = "home"
        st.session_state.page = current_page

render_fn = page_map.get(current_page, page_home.render)
render_fn()


