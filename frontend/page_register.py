"""
page_register.py – User registration page.
Clean, modern, minimalist signup matching MoodMentor design spec.
"""

import re
import streamlit as st
from frontend import api_client

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def render() -> None:
    if st.session_state.token:
        st.session_state.page = "dashboard"
        st.rerun()

    is_dark = bool(st.session_state.get("dark_mode", False))

    if is_dark:
        form_bg = "#1c1827"
        form_border = "#362e45"
        form_shadow = "0 10px 25px -5px rgba(0, 0, 0, 0.45), 0 8px 10px -6px rgba(0, 0, 0, 0.3)"
        badge_bg = "#2b1f36"
        badge_border = "#4a345e"
        heading_color = "#f5e6f3"
        sub_color = "#a098ad"
        label_color = "#e2b4d8"
        input_bg = "#221d30"
        input_border = "#362e45"
        input_text = "#f3ecf6"
        focus_border = "#c06c84"
        btn_bg = "#7e3b75"
        btn_hover = "#96478c"
        link_color = "#c06c84"
        link_hover = "#e2b4d8"
        footer_text = "#a098ad"
    else:
        form_bg = "#ffffff"
        form_border = "#e8e2dc"
        form_shadow = "0 10px 25px -5px rgba(74, 37, 69, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.02)"
        badge_bg = "#f6f2f8"
        badge_border = "#e2d8e6"
        heading_color = "#4a2545"
        sub_color = "#64748b"
        label_color = "#4a2545"
        input_bg = "#ffffff"
        input_border = "#dcd5e2"
        input_text = "#2b2d42"
        focus_border = "#4a2545"
        btn_bg = "#4a2545"
        btn_hover = "#63325c"
        link_color = "#4a2545"
        link_hover = "#63325c"
        footer_text = "#64748b"

    # Scoped card CSS matching reference design with dynamic light/dark mode palette
    st.markdown(
        f"""
<style>
/* Reset columns so spacer columns remain 100% transparent and invisible */
div[data-testid="stColumn"] {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}}

/* Centered auth card styling - target strictly the form */
div[data-testid="stForm"] {{
    background: {form_bg} !important;
    border: 1px solid {form_border} !important;
    border-radius: 16px !important;
    padding: 38px 36px 30px 36px !important;
    box-shadow: {form_shadow} !important;
    margin-top: 1.5rem !important;
}}

/* Auth action button */
div[data-testid="stFormSubmitButton"] button {{
    background: {btn_bg} !important;
    border: 1.5px solid {btn_bg} !important;
    border-radius: 10px !important;
    min-height: 44px !important;
    height: 44px !important;
    color: #ffffff !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25) !important;
    margin-top: 12px !important;
    transition: all 0.15s ease-in-out !important;
    width: 100% !important;
}}

div[data-testid="stFormSubmitButton"] button:hover {{
    background: {btn_hover} !important;
    border-color: {btn_hover} !important;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35) !important;
    transform: translateY(-1px) !important;
}}

div[data-testid="stFormSubmitButton"] button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
}}

/* Form inputs & labels inside card */
div[data-testid="stTextInput"] label p {{
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: {label_color} !important;
    margin-bottom: 3px !important;
}}

div[data-baseweb="input"] {{
    background-color: {input_bg} !important;
    border: 1.5px solid {input_border} !important;
    border-radius: 10px !important;
    height: 44px !important;
    overflow: hidden !important;
}}

div[data-baseweb="input"]:focus-within {{
    border-color: {focus_border} !important;
    box-shadow: 0 0 0 3px rgba(192, 108, 132, 0.2) !important;
}}

div[data-baseweb="base-input"] {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
}}

div[data-baseweb="input"] button,
div[data-baseweb="input"] [role="button"],
div[data-baseweb="input"] > div:last-child {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    color: {sub_color} !important;
}}

.stTextInput input,
input[type="password"],
input[type="text"] {{
    background: transparent !important;
    color: {input_text} !important;
    -webkit-text-fill-color: {input_text} !important;
}}

/* Inline Sign In link button */
div.st-key-register_to_login button {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: {link_color} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    padding: 0 !important;
    min-height: auto !important;
    height: auto !important;
    width: auto !important;
    text-decoration: underline !important;
    cursor: pointer !important;
}}

div.st-key-register_to_login button:hover {{
    color: {link_hover} !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}}

div.st-key-register_to_login button * {{
    color: {link_color} !important;
    -webkit-text-fill-color: {link_color} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
}}

div.st-key-register_to_login button:hover * {{
    color: {link_hover} !important;
    -webkit-text-fill-color: {link_hover} !important;
}}
</style>
""",
        unsafe_allow_html=True,
    )

    col_l, col_center, col_r = st.columns([1.1, 1.3, 1.1])
    with col_center:
        with st.form("register_form", border=False):
            st.markdown(
                f"""
<div style="text-align: center; margin-bottom: 22px;">
    <div style="display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; background: {badge_bg}; border: 1px solid {badge_border}; border-radius: 12px; margin-bottom: 14px;">
        <span style="font-size: 20px;">💬</span>
    </div>
    <h2 style="font-size: 1.65rem; font-weight: 700; color: {heading_color}; margin: 0 0 6px 0; letter-spacing: -0.02em;">Create Your Account</h2>
    <p style="color: {sub_color}; font-size: 0.90rem; margin: 0;">Sign up to access your private MoodMentor space</p>
</div>
""",
                unsafe_allow_html=True,
            )
            name = st.text_input("Full Name", placeholder="e.g. Alex Morgan")
            email = st.text_input("Work Email Address", placeholder="name@email.com")
            password = st.text_input("Password", type="password", placeholder="At least 6 characters")
            as_admin = st.checkbox("Register as Administrator (requires Admin Setup Key)", value=False)
            admin_key = ""
            if as_admin:
                admin_key = st.text_input("Admin Setup Key", type="password", placeholder="Enter admin setup key")
            submitted = st.form_submit_button("Create Account →", use_container_width=True)

        # Footer navigation row cleanly below the card
        col_txt, col_act = st.columns([1.15, 1.05], vertical_alignment="center")
        with col_txt:
            st.markdown(
                f"<p style='text-align: right; color: {footer_text}; font-size: 0.88rem; margin: 0;'>Already have an account?</p>",
                unsafe_allow_html=True,
            )
        with col_act:
            if st.button("Sign In", key="register_to_login"):
                st.session_state.page = "login"
                st.rerun()

    # Handle form submission result
    if submitted:
        errors = []
        if not name.strip():
            errors.append("Please enter your display name.")
        if not email.strip():
            errors.append("Please enter a valid email address.")
        elif not _EMAIL_RE.match(email.strip()):
            errors.append("The email format appears invalid.")
        if not password:
            errors.append("Please provide a password.")
        elif len(password) < 6:
            errors.append("Password must be at least 6 characters.")

        if as_admin and not admin_key.strip():
            errors.append("Please enter the Admin Setup Key to register an administrator account.")

        if errors:
            for e in errors:
                st.error(e)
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

        if resp.get("status_code") == 201:
            st.success("Account created successfully! Please sign in with your credentials.")
            st.session_state.page = "login"
            st.rerun()
        elif resp.get("status_code") == 403:
            st.error(resp.get("data", {}).get("detail", "Invalid admin setup key."))
        elif resp.get("status_code") == 409:
            st.error("An account with this email address is already registered.")
        elif resp.get("status_code") in (503, 504):
            st.error(resp.get("error", "Backend server is unavailable. Please verify the backend is running on port 8000."))
        elif resp.get("status_code") == 422:
            detail = resp["data"].get("detail", "Validation error occurred.")
            st.error(f"Validation error: {detail}")
        else:
            st.error("Registration could not be completed. Please try again.")
