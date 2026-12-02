"""
page_profile.py – Authenticated profile, theme-consistent account settings, and privacy controls.
"""

import streamlit as st
from frontend import api_client
from frontend.theme import get_current_theme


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

    t = get_current_theme()

    st.markdown(
        f"""
<style>
div[data-testid="stFormSubmitButton"] button {{
    background: {t['accent']} !important;
    color: #ffffff !important;
    border: 1.5px solid {t['accent']} !important;
    border-radius: 8px !important;
    min-height: 40px !important;
    height: 40px !important;
    font-weight: 600 !important;
    width: 100% !important;
    box-shadow: 0 2px 6px rgba(74, 37, 69, 0.2) !important;
}}
div[data-testid="stFormSubmitButton"] button:hover {{
    background: {t['accent_hover']} !important;
    border-color: {t['accent_hover']} !important;
}}
div[data-testid="stFormSubmitButton"] button * {{
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-weight: 600 !important;
}}
</style>
""",
        unsafe_allow_html=True,
    )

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

    hist_resp = api_client.get_history(token, limit=1)
    total_analyses = 0
    if hist_resp.get("status_code") == 200:
        total_analyses = hist_resp.get("data", {}).get("total", 0)

    initials = "".join([part[0].upper() for part in user_name.split()[:2]]) or "U"
    st.markdown(
        f"""
<div class="profile-header-card">
    <div class="profile-avatar">{initials}</div>
    <div style="flex: 1;">
        <h2 style="margin: 0; color: {t['heading_color']};">{user_name}</h2>
        <div style="color: {t['text_secondary']}; font-size: 0.95rem; margin-top: 4px;">{user_email}</div>
        <div style="color: {t['text_muted']}; font-size: 0.85rem; margin-top: 2px;">Member since: {created_at}</div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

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

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
        if st.button("Sign Out of MoodMentor", key="btn_profile_logout"):
            st.session_state.token = None
            st.session_state.user = None
            st.session_state.page = "home"
            st.rerun()

        st.markdown("---")
        st.markdown("### Data & Account Controls")
        st.caption("Exercise full opt-out and deletion rights over your stored reflections and account.")

        p_c1, p_c2 = st.columns(2)
        with p_c1:
            if not st.session_state.get("confirm_profile_clear"):
                if st.button("🧹 Clear All History", key="btn_profile_clear_init", use_container_width=True):
                    st.session_state["confirm_profile_clear"] = True
                    st.rerun()
            else:
                st.warning("Erase all saved reflections & habits?")
                if st.button("Confirm Clear Data", key="btn_profile_clear_yes", use_container_width=True):
                    clr = api_client.clear_all_history(token)
                    st.session_state["confirm_profile_clear"] = False
                    if clr.get("status_code") == 200:
                        st.session_state.pop("analysis_results", None)
                        st.success("All history and habits cleared.")
                        st.rerun()
                    else:
                        st.error("Could not clear data.")
                if st.button("Cancel", key="btn_profile_clear_no", use_container_width=True):
                    st.session_state["confirm_profile_clear"] = False
                    st.rerun()

        with p_c2:
            if not st.session_state.get("confirm_delete_account"):
                if st.button("🗑️ Delete Account", key="btn_profile_del_init", use_container_width=True):
                    st.session_state["confirm_delete_account"] = True
                    st.rerun()
            else:
                st.error("Permanently delete account and all data?")
                if st.button("Confirm Delete Account", key="btn_profile_del_yes", use_container_width=True):
                    d_resp = api_client.delete_account(token)
                    if d_resp.get("status_code") == 200:
                        st.session_state.clear()
                        st.toast("Your account and all associated data have been permanently deleted.")
                        st.rerun()
                    else:
                        st.error("Could not delete account.")
                if st.button("Keep Account", key="btn_profile_del_no", use_container_width=True):
                    st.session_state["confirm_delete_account"] = False
                    st.rerun()

    with col_right:
        st.markdown("### Activity & Privacy")
        st.markdown(
            f"""
<div class="stat-card" style="margin-bottom: 1rem;">
    <div class="stat-title">Lifetime Analyses Saved</div>
    <div class="stat-value">{total_analyses}</div>
    <div style="font-size: 0.82rem; color: {t['text_muted']}; margin-top: 4px;">Tied strictly to your user ID</div>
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
        Records are never visible to other users. You retain full control to view, export, clear, 
        or permanently delete your account and entries at any time.
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.caption(
        "MoodMentor • Developed for Infosys Springboard Virtual Internship 7.0"
    )
