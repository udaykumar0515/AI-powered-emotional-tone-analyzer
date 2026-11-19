"""
page_login.py – User authentication page.
Clean, modern, minimalist login matching MoodMentor design spec.
"""

import streamlit as st
from frontend import api_client


def render() -> None:
    if st.session_state.token:
        st.session_state.page = "dashboard"
        st.rerun()

    # Scoped card CSS matching reference design with signature warm brown/plum #4a2545
    st.markdown(
        """
<style>
/* Reset columns so spacer columns remain 100% transparent and invisible */
div[data-testid="stColumn"] {
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}

/* Centered white auth card styling - target strictly the form */
div[data-testid="stForm"] {
    background: #ffffff !important;
    border: 1px solid #e8e2dc !important;
    border-radius: 16px !important;
    padding: 38px 36px 30px 36px !important;
    box-shadow: 0 10px 25px -5px rgba(74, 37, 69, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.02) !important;
    margin-top: 1.5rem !important;
}

/* Auth action button: signature warm brown/plum #4a2545 */
div[data-testid="stFormSubmitButton"] button {
    background: #4a2545 !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 10px !important;
    min-height: 44px !important;
    height: 44px !important;
    color: #ffffff !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 14px rgba(74, 37, 69, 0.25) !important;
    margin-top: 12px !important;
    transition: all 0.15s ease-in-out !important;
    width: 100% !important;
}

div[data-testid="stFormSubmitButton"] button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
    box-shadow: 0 6px 18px rgba(74, 37, 69, 0.35) !important;
    transform: translateY(-1px) !important;
}

div[data-testid="stFormSubmitButton"] button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
}

/* Form inputs & labels inside card */
div[data-testid="stTextInput"] label p {
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: #4a2545 !important;
    margin-bottom: 3px !important;
}

div[data-baseweb="input"] {
    background-color: #ffffff !important;
    border: 1.5px solid #dcd5e2 !important;
    border-radius: 10px !important;
    height: 44px !important;
    overflow: hidden !important;
}

div[data-baseweb="input"]:focus-within {
    border-color: #4a2545 !important;
    box-shadow: 0 0 0 3px rgba(74, 37, 69, 0.12) !important;
}

div[data-baseweb="base-input"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
}

div[data-baseweb="input"] button,
div[data-baseweb="input"] [role="button"],
div[data-baseweb="input"] > div:last-child {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    color: #64748b !important;
}

.stTextInput input,
input[type="password"],
input[type="text"] {
    background: transparent !important;
}

/* Inline Create Account link button */
div.st-key-login_to_register button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: #4a2545 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    padding: 0 !important;
    min-height: auto !important;
    height: auto !important;
    width: auto !important;
    text-decoration: underline !important;
    cursor: pointer !important;
}

div.st-key-login_to_register button:hover {
    color: #63325c !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

div.st-key-login_to_register button * {
    color: #4a2545 !important;
    -webkit-text-fill-color: #4a2545 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
}

.dark-mode-pill {
    position: fixed;
    bottom: 24px;
    right: 28px;
    background: #ffffff;
    border: 1px solid #e8e2dc;
    border-radius: 20px;
    padding: 6px 14px;
    font-size: 0.82rem;
    font-weight: 500;
    color: #64748b;
    box-shadow: 0 2px 8px rgba(74, 37, 69, 0.05);
    display: inline-flex;
    align-items: center;
    gap: 6px;
    z-index: 999;
    user-select: none;
}
</style>
""",
        unsafe_allow_html=True,
    )

    col_l, col_center, col_r = st.columns([1.1, 1.3, 1.1])
    with col_center:
        with st.form("login_form", border=False):
            st.markdown(
                """
<div style="text-align: center; margin-bottom: 22px;">
    <div style="display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; background: #f6f2f8; border: 1px solid #e2d8e6; border-radius: 12px; margin-bottom: 14px;">
        <span style="font-size: 20px;">💬</span>
    </div>
    <h2 style="font-size: 1.65rem; font-weight: 700; color: #4a2545; margin: 0 0 6px 0; letter-spacing: -0.02em;">Welcome Back</h2>
    <p style="color: #64748b; font-size: 0.90rem; margin: 0;">Sign in to your private MoodMentor space</p>
</div>
""",
                unsafe_allow_html=True,
            )
            email = st.text_input("Work Email Address", placeholder="name@email.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Sign In to Your Space →", use_container_width=True)

        # Footer navigation row cleanly below the card
        col_txt, col_act = st.columns([1.1, 1.1], vertical_alignment="center")
        with col_txt:
            st.markdown(
                "<p style='text-align: right; color: #64748b; font-size: 0.88rem; margin: 0;'>New to MoodMentor?</p>",
                unsafe_allow_html=True,
            )
        with col_act:
            if st.button("Create an account", key="login_to_register"):
                st.session_state.page = "register"
                st.rerun()

    # Dark mode pill matching reference design
    st.markdown('<div class="dark-mode-pill"><span>🌙</span> Dark mode</div>', unsafe_allow_html=True)

    # Handle form submission result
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
