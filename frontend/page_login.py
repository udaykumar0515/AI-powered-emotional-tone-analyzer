"""
page_login.py – User authentication page.
"""

import streamlit as st
from frontend import api_client


def render() -> None:
    if st.session_state.token:
        st.session_state.page = "dashboard"
        st.rerun()

    st.markdown(
        """
<div style="text-align: center; margin-bottom: 24px;">
    <h2 style="color: #4a2545; margin: 0 0 6px 0;">Welcome Back</h2>
    <p style="color: #5a5f73; font-size: 0.98rem; margin: 0;">Sign in to access your dashboard and reflections.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    with st.form("login_form"):
        email = st.text_input("Work or Personal Email", placeholder="name@example.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submitted = st.form_submit_button("Sign In to MoodMentor", use_container_width=True)

    if submitted:
        if not email.strip() or not password:
            st.error("Please provide both your email address and password.")
            return

        with st.spinner("Authenticating credentials…"):
            try:
                resp = api_client.login(email.strip(), password)
            except Exception:
                st.error("Could not reach backend API. Please verify the server is running.")
                return

        if resp.get("status_code") == 200:
            token = resp["data"]["access_token"]
            st.session_state.token = token

            # Fetch user profile safely
            try:
                me = api_client.get_me(token)
                if me.get("status_code") == 200:
                    st.session_state.user = me.get("data", {})
                else:
                    st.session_state.user = {"email": email.strip(), "name": email.strip().split("@")[0].capitalize()}
            except Exception:
                st.session_state.user = {"email": email.strip(), "name": email.strip().split("@")[0].capitalize()}

            st.success("Authentication successful. Redirecting to dashboard…")
            st.session_state.page = "dashboard"
            st.rerun()
        elif resp.get("status_code") == 401:
            st.error("Incorrect email or password. Please try again.")
        elif resp.get("status_code") in (503, 504):
            st.error(resp.get("error", "Backend server is unavailable. Please verify the backend is running on port 8000."))
        else:
            st.error("Unable to sign in. Please verify your credentials.")

    st.markdown("<hr style='margin: 1.75rem 0 1rem 0;'>", unsafe_allow_html=True)
    st.markdown(
        "<div style='text-align: center; color: #5a5f73; font-size: 0.92rem; margin-bottom: 8px;'>New to MoodMentor?</div>",
        unsafe_allow_html=True,
    )
    if st.button("Create an account", key="login_to_register", use_container_width=True):
        st.session_state.page = "register"
        st.rerun()
