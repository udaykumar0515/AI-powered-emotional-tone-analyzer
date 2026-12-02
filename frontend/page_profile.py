"""
page_profile.py – Authenticated profile, demographic/wellness preferences, and privacy controls.
"""

import streamlit as st
from frontend import api_client
from frontend.theme import get_current_theme

_GENDER_OPTIONS = ["Prefer not to say", "Male", "Female", "Non-binary", "Other"]
_GOAL_OPTIONS = [
    "General Well-Being",
    "Stress Management",
    "Work-Life Balance",
    "Emotional Awareness",
    "Better Focus",
    "Mindful Habits",
]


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
    user_age = user.get("age")
    user_gender = user.get("gender") or "Prefer not to say"
    user_occupation = user.get("occupation") or ""
    user_goal = user.get("wellness_goal") or "General Well-Being"
    created_at = user.get("created_at", "")[:10]

    hist_resp = api_client.get_history(token, limit=1)
    total_analyses = 0
    if hist_resp.get("status_code") == 200:
        total_analyses = hist_resp.get("data", {}).get("total", 0)

    # Clean profile header card (without stray avatar badge)
    meta_parts = [f"Member since: {created_at}"]
    if user_age:
        meta_parts.append(f"Age: {user_age}")
    if user.get("gender") and user.get("gender") != "Prefer not to say":
        meta_parts.append(f"Gender: {user['gender']}")
    if user_occupation:
        meta_parts.append(f"Role: {user_occupation}")
    meta_line = "  •  ".join(meta_parts)

    st.markdown(
        f"""
<div class="welcome-card" style="margin-bottom: 1.25rem;">
    <h2 style="margin: 0; color: {t['heading_color']};">{user_name}</h2>
    <div style="color: {t['text_secondary']}; font-size: 0.95rem; margin-top: 4px;">{user_email}</div>
    <div style="color: {t['text_muted']}; font-size: 0.85rem; margin-top: 4px;">{meta_line}</div>
</div>
""",
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1.1, 0.9])

    with col_left:
        st.markdown("### Account Settings")
        with st.form("profile_form"):
            new_name = st.text_input("Full Name", value=user_name, key="profile_edit_name")

            f_col1, f_col2 = st.columns(2)
            with f_col1:
                age_val = st.number_input(
                    "Age (optional, 0 = unset)",
                    min_value=0,
                    max_value=120,
                    value=int(user_age) if user_age else 0,
                    step=1,
                    key="profile_edit_age",
                )
            with f_col2:
                gender_idx = _GENDER_OPTIONS.index(user_gender) if user_gender in _GENDER_OPTIONS else 0
                new_gender = st.selectbox(
                    "Gender",
                    options=_GENDER_OPTIONS,
                    index=gender_idx,
                    key="profile_edit_gender",
                )

            f_col3, f_col4 = st.columns(2)
            with f_col3:
                new_occupation = st.text_input(
                    "Role / Occupation",
                    value=user_occupation,
                    placeholder="e.g., Software Engineer, Student",
                    key="profile_edit_occupation",
                )
            with f_col4:
                goal_idx = _GOAL_OPTIONS.index(user_goal) if user_goal in _GOAL_OPTIONS else 0
                new_goal = st.selectbox(
                    "Wellness Focus",
                    options=_GOAL_OPTIONS,
                    index=goal_idx,
                    key="profile_edit_goal",
                )

            submitted = st.form_submit_button("Save Profile Details", use_container_width=True)

        if submitted:
            if not new_name.strip():
                st.error("Display name cannot be empty.")
            elif 1 <= age_val < 13:
                st.error("If provided, age must be at least 13.")
            else:
                parsed_age = int(age_val) if age_val >= 13 else None
                parsed_gender = None if new_gender == "Prefer not to say" else new_gender
                update_resp = api_client.update_profile(
                    token=token,
                    name=new_name.strip(),
                    age=parsed_age,
                    gender=parsed_gender,
                    occupation=new_occupation.strip() or None,
                    wellness_goal=new_goal,
                )
                if update_resp["status_code"] == 200:
                    st.session_state.user = update_resp["data"]
                    st.success("Profile details updated successfully.")
                    st.rerun()
                elif update_resp["status_code"] == 401:
                    st.error("Session expired. Please log in again.")
                    st.session_state.token = None
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    detail = update_resp.get("data", {}).get("detail", "Could not update profile.")
                    st.error(detail)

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
        Your analysis reflections and profile details are strictly isolated to your authenticated account. 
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
