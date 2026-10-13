import streamlit as st

from db_functions import (
    get_user_by_id,
    get_user_by_username,
    authenticate_user,
    update_username,
    update_password,
)

from ui_functions import apply_theme, page_title, section_title


# =========================================================
# PAGE SETUP
# =========================================================

apply_theme()

page_title(
    "Account Settings",
    "Manage your MK Agro login username and password securely."
)


# =========================================================
# FIND CURRENTLY LOGGED-IN USER
# =========================================================

def get_logged_in_user():
    """
    Find the logged-in account using common session-state keys.
    The main application should store user_id or username after login.
    """

    user_id = st.session_state.get("user_id")

    if user_id is not None:
        return get_user_by_id(user_id)

    username = st.session_state.get("username")

    if username:
        return get_user_by_username(username)

    # Support applications that store the authenticated user as a dict.
    for key in ("user", "current_user", "logged_in_user"):
        user = st.session_state.get(key)

        if isinstance(user, dict):
            if user.get("user_id") is not None:
                return get_user_by_id(user["user_id"])

            if user.get("username"):
                return get_user_by_username(user["username"])

    return None


try:
    current_user = get_logged_in_user()
except Exception as error:
    st.error(f"Could not load your account: {error}")
    st.stop()


if not current_user:
    st.error(
        "Your logged-in account could not be identified. "
        "Please log out and log in again. If this continues, "
        "the login section in mk_agro/main.py must store your user ID "
        "in st.session_state['user_id']."
    )
    st.stop()


user_id = current_user["user_id"]
current_username = current_user["username"]


# =========================================================
# ACCOUNT OVERVIEW
# =========================================================

section_title(
    "Your Account",
    "Your account details are stored in the MK Agro SQLite database."
)

col1, col2 = st.columns(2)

with col1:
    st.metric("User ID", str(user_id))

with col2:
    st.metric("Current Username", current_username)

st.markdown("---")


# =========================================================
# CHANGE USERNAME
# =========================================================

section_title(
    "Change Username",
    "Choose a new username for future logins."
)

with st.form("change_username_form"):

    new_username = st.text_input(
        "New Username",
        placeholder="Enter your new username",
        max_chars=50,
    ).strip()

    confirm_username = st.text_input(
        "Confirm New Username",
        placeholder="Enter the new username again",
        max_chars=50,
    ).strip()

    username_current_password = st.text_input(
        "Current Password",
        type="password",
        placeholder="Enter your current password",
    )

    change_username_button = st.form_submit_button(
        "Update Username",
        use_container_width=True,
    )

    if change_username_button:

        if not new_username:
            st.error("Please enter a new username.")

        elif len(new_username) < 3:
            st.error(
                "Username must contain at least 3 characters."
            )

        elif new_username != confirm_username:
            st.error("The two usernames do not match.")

        elif new_username == current_username:
            st.warning(
                "Your new username is the same as your current username."
            )

        elif not username_current_password:
            st.error("Please enter your current password.")

        else:
            try:
                # Verify the current password before changing the username.
                authenticated_user = authenticate_user(
                    current_username,
                    username_current_password,
                )

                if not authenticated_user:
                    st.error("Your current password is incorrect.")

                else:
                    # Check whether another account already uses this name.
                    existing_user = get_user_by_username(new_username)

                    if existing_user and (
                        existing_user["user_id"] != user_id
                    ):
                        st.error(
                            "This username is already taken. "
                            "Please choose another one."
                        )

                    else:
                        updated = update_username(
                            user_id,
                            new_username,
                        )

                        if updated:
                            # Update common session-state username fields.
                            st.session_state["username"] = new_username

                            for key in (
                                "user",
                                "current_user",
                                "logged_in_user",
                            ):
                                stored_user = st.session_state.get(key)

                                if (
                                    isinstance(stored_user, dict)
                                    and stored_user.get("user_id") == user_id
                                ):
                                    stored_user["username"] = new_username

                            st.success(
                                "Username updated successfully! "
                                "Use your new username the next time you log in."
                            )
                            st.rerun()

                        else:
                            st.error(
                                "The username could not be updated. "
                                "Please log in again and retry."
                            )

            except Exception as error:
                st.error(
                    f"Could not update the username: {error}"
                )


st.markdown("---")


# =========================================================
# CHANGE PASSWORD
# =========================================================

section_title(
    "Change Password",
    "Use a strong password and do not share it with anyone."
)

with st.form("change_password_form"):

    old_password = st.text_input(
        "Current Password",
        type="password",
        placeholder="Enter your current password",
    )

    new_password = st.text_input(
        "New Password",
        type="password",
        placeholder="Enter a new password",
    )

    confirm_password = st.text_input(
        "Confirm New Password",
        type="password",
        placeholder="Enter the new password again",
    )

    change_password_button = st.form_submit_button(
        "Update Password",
        use_container_width=True,
    )

    if change_password_button:

        if not old_password or not new_password or not confirm_password:
            st.error("Please complete all password fields.")

        elif not authenticate_user(current_username, old_password):
            st.error("Your current password is incorrect.")

        elif len(new_password) < 8:
            st.error(
                "Your new password must contain at least 8 characters."
            )

        elif new_password != confirm_password:
            st.error("The new passwords do not match.")

        elif old_password == new_password:
            st.warning(
                "Your new password must be different from your current password."
            )

        else:
            try:
                updated = update_password(
                    user_id,
                    new_password,
                )

                if updated:
                    st.success(
                        "Password changed successfully! "
                        "Your new password will be used for future logins."
                    )

                else:
                    st.error(
                        "The password could not be changed. "
                        "Please log in again and retry."
                    )

            except Exception as error:
                st.error(
                    f"Could not update the password: {error}"
                )


# =========================================================
# SECURITY REMINDER
# =========================================================

st.markdown("---")

st.info(
    "Security reminder: Never share your password. "
    "If you change your username, use the new username at your next login. "
    "Your customer, invoice, and payment records are not changed by these settings."
)
