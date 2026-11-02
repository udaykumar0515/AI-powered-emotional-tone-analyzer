"""
page_register.py – User registration page.
"""

import re
import streamlit as st
from frontend import api_client

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def render() -> None:
    if st.session_state.token:
        st.session_state.page = "dashboard"
        st.rerun()

    st.markdown(
        """
<div style="text-align: center; margin-bottom: 24px;">
    <h2 style="color: #4a2545; margin: 0 0 6px 0;">Create Your Account</h2>
    <p style="color: #5a5f73; font-size: 0.98rem; margin: 0;">Begin reflecting on emotional tone and communication patterns.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    with st.form("register_form"):
        name = st.text_input("Full Name", placeholder="e.g. Alex Morgan")
        email = st.text_input("Email Address", placeholder="alex@company.com")
        password = st.text_input("Create Password", type="password", placeholder="At least 6 characters")
        submitted = st.form_submit_button("Create Account", use_container_width=True)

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

        if errors:
            for e in errors:
                st.error(e)
            return

        with st.spinner("Creating your private account…"):
            try:
                resp = api_client.register(name.strip(), email.strip(), password)
            except Exception:
                st.error("Could not reach backend API. Is the server running?")
                return

        if resp.get("status_code") == 201:
            st.success("Account created successfully! Please sign in with your credentials.")
            st.session_state.page = "login"
            st.rerun()
        elif resp.get("status_code") == 409:
            st.error("An account with this email address is already registered.")
        elif resp.get("status_code") in (503, 504):
            st.error(resp.get("error", "Backend server is unavailable. Please verify the backend is running on port 8000."))
        elif resp.get("status_code") == 422:
            detail = resp["data"].get("detail", "Validation error occurred.")
            st.error(f"Validation error: {detail}")
        else:
            st.error("Registration could not be completed. Please try again.")

    st.markdown("<hr style='margin: 1.75rem 0 1rem 0;'>", unsafe_allow_html=True)
    st.markdown(
        "<div style='text-align: center; color: #5a5f73; font-size: 0.92rem; margin-bottom: 8px;'>Already have an account?</div>",
        unsafe_allow_html=True,
    )
    if st.button("Sign In instead", key="register_to_login", use_container_width=True):
        st.session_state.page = "login"
        st.rerun()
