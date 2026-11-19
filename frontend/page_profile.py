"""
page_profile.py – Authenticated profile and account management page for Milestone 2.
"""

import streamlit as st
from frontend import api_client


def _require_auth() -> bool:
    if not st.session_state.token:
        st.warning("Please log in to view your profile.")
        if st.button("Go to login", key="profile_go_login"):
            st.session_state.page = "login"
            st.rerun()
        return False
    return True


def render() -> None:
    if not _require_auth():
        return

    st.markdown(
        """
<style>
div[data-testid="stFormSubmitButton"] button {
    background: #4a2545 !important;
    color: #ffffff !important;
    border: 1.5px solid #4a2545 !important;
    border-radius: 8px !important;
    min-height: 40px !important;
    height: 40px !important;
    font-weight: 600 !important;
    width: 100% !important;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.2) !important;
}
div[data-testid="stFormSubmitButton"] button:hover {
    background: #63325c !important;
    border-color: #63325c !important;
    box-shadow: 0 4px 12px rgba(74, 37, 69, 0.3) !important;
}
div[data-testid="stFormSubmitButton"] button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
}
</style>
""",
        unsafe_allow_html=True,
    )

    # Fetch fresh user profile
    token = st.session_state.token
    resp = api_client.get_profile(token)
    if resp["status_code"] == 401:
        st.error("Session expired. Please log in again.")
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
        return

    if resp["status_code"] != 200:
        st.error("Could not load profile. Please verify backend connectivity.")
        return

    user = resp["data"]
    user_name = user.get("name", "User")
    user_email = user.get("email", "")
    created_at = user.get("created_at", "")[:10]

    # Fetch history count for profile stat
    hist_resp = api_client.get_history(token, limit=1)
    total_analyses = 0
    if hist_resp.get("status_code") == 200:
        total_analyses = hist_resp.get("data", {}).get("total", 0)

    # Header Card
    initials = "".join([part[0].upper() for part in user_name.split()[:2]]) or "U"
    st.markdown(
        f"""
<div class="profile-header-card">
    <div class="profile-avatar">{initials}</div>
    <div style="flex: 1;">
        <h2 style="margin: 0; color: #4a2545;">{user_name}</h2>
        <div style="color: #6b7280; font-size: 0.95rem; margin-top: 4px;">{user_email}</div>
        <div style="color: #8c8fa1; font-size: 0.85rem; margin-top: 2px;">Member since: {created_at}</div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Two column layout: Account Details & Edit / Privacy
    col_left, col_right = st.columns([1.1, 0.9])

    with col_left:
        st.markdown("### Account Settings")
        with st.form("profile_form"):
            new_name = st.text_input("Full Name", value=user_name, key="profile_edit_name")
            submitted = st.form_submit_button("Update Display Name", use_container_width=True)

        if submitted:
            if not new_name.strip():
                st.error("Display name cannot be empty.")
            else:
                update_resp = api_client.update_profile(token, new_name.strip())
                if update_resp["status_code"] == 200:
                    st.session_state.user = update_resp["data"]
                    st.success("Display name updated successfully.")
                    st.rerun()
                elif update_resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    st.error("Could not update name.")

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
        if st.button("Sign Out of MoodMentor", key="btn_profile_logout"):
            st.session_state.token = None
            st.session_state.user = None
            st.session_state.page = "home"
            st.rerun()

    with col_right:
        st.markdown("### Activity & Privacy")
        st.markdown(
            f"""
<div class="stat-card" style="margin-bottom: 1rem;">
    <div class="stat-title">Lifetime Analyses Saved</div>
    <div class="stat-value">{total_analyses}</div>
    <div style="font-size: 0.82rem; color: #6b7280; margin-top: 4px;">Tied strictly to your user ID</div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            """
<div class="feature-box" style="margin-bottom: 0;">
    <div class="feature-icon">🛡️</div>
    <div class="feature-title">Data Privacy & Isolation</div>
    <div class="feature-desc" style="font-size: 0.85rem; line-height: 1.45;">
        Your analysis reflections are strictly isolated to your authenticated account. 
        Records are never visible to other users. You retain full control to view or delete 
        entries at any time from the <b>Analysis History</b> tab.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "MoodMentor Milestone 2 • Developed for Infosys Springboard Virtual Internship 7.0"
    )
