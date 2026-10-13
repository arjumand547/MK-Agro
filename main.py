
import streamlit as st
import runpy
from pathlib import Path

from db_functions import (
    initialize_database,
    get_all_users,
    create_user,
    authenticate_user,
)

from ui_functions import (
    configure_page,
    apply_theme,
    render_header,
    page_title,
    section_title,
    render_footer,
)


# ==================================================
# 1. PAGE SETUP AND SHARED THEME
# ==================================================

# Must run before other Streamlit page commands.
configure_page()
apply_theme()

# Initialize the existing database.
# This does not intentionally delete existing records.
initialize_database()


# ==================================================
# 2. SESSION STATE
# ==================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "username" not in st.session_state:
    st.session_state.username = ""

if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"


# ==================================================
# 3. APPLICATION HEADER
# ==================================================

render_header(
    "MK Agro",
    "Customer & Payment Management System"
)


# ==================================================
# 4. LOGIN AND FIRST-TIME ACCOUNT CREATION
# ==================================================

def show_authentication_page():
    page_title(
        "Welcome to MK Agro",
        "Sign in to manage customers, sales and payments."
    )

    try:
        users = get_all_users()
    except Exception as error:
        st.error("Unable to read user accounts from the database.")
        st.code(str(error))
        return

    # ----------------------------------------------
    # First account: create the initial administrator
    # ----------------------------------------------

    if not users:
        section_title(
            "Create Your First Account",
            "Set up the first account to access MK Agro."
        )

        with st.form("first_account_form"):
            username = st.text_input(
                "Username",
                placeholder="Enter a username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="At least 8 characters"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Enter the password again"
            )

            create_account = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if create_account:
            username = username.strip()

            if not username or not password:
                st.error("Please enter a username and password.")

            elif len(password) < 8:
                st.error("Use a password with at least 8 characters.")

            elif password != confirm_password:
                st.error("The passwords do not match.")

            else:
                try:
                    user_id = create_user(username, password)

                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.username = username
                    st.session_state.current_page = "Home"

                    st.rerun()

                except Exception as error:
                    st.error("Account creation failed.")
                    st.code(str(error))

    # ----------------------------------------------
    # Existing users: login
    # ----------------------------------------------

    else:
        section_title(
            "Sign In",
            "Enter your account details to continue."
        )

        with st.form("login_form"):
            username = st.text_input(
                "Username",
                placeholder="Enter your username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            login = st.form_submit_button(
                "Sign In",
                use_container_width=True
            )

        if login:
            if not username.strip() or not password:
                st.error("Please enter both username and password.")

            else:
                try:
                    user = authenticate_user(
                        username.strip(),
                        password
                    )

                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user_id = user["user_id"]
                        st.session_state.username = user["username"]
                        st.session_state.current_page = "Home"

                        st.rerun()

                    else:
                        st.error("Incorrect username or password.")

                except Exception as error:
                    st.error("Unable to sign in.")
                    st.code(str(error))


# ==================================================
# 5. HOME PAGE
# ==================================================

def show_home_page():
    page_title(
        "Welcome to MK Agro",
        "Your business management workspace."
    )

    st.markdown(
        f"### Assalam-o-Alaikum, {st.session_state.username}! 🌱"
    )

    st.write(
        "Manage your customers, record sales, track outstanding "
        "balances, receive payments and access invoices from "
        "one place."
    )

    section_title(
        "Get Started",
        "Choose a section from the navigation buttons above."
    )

    # Quick shortcuts
    shortcut_columns = st.columns(2)

    shortcuts = [
        ("👥 Customers", "Customers"),
        ("➕ Add Record", "Add Records"),
    ]

    for index, (label, destination) in enumerate(shortcuts):
        with shortcut_columns[index]:
            if st.button(
                label,
                key=f"home_{destination}",
                use_container_width=True
            ):
                st.session_state.current_page = destination
                st.rerun()

    st.info(
        "Tip: Record every sale and payment so customer balances "
        "remain accurate."
    )


# ==================================================
# 6. NAVIGATION
# ==================================================

NAVIGATION = [
    ("🏠 Home", "Home", None),
    ("📊 Dashboard", "Dashboard", "dashboard.py"),
    ("👥 Customers", "Customers", "customer.py"),
    ("➕ Add Records", "Add Records", "add_record.py"),
    ("🧾 Invoices", "Invoices", "invoices.py"),
    ("⚙️ Account", "Account", "account.py"),
    ("🛡️ Backup & Restore", "Backup & Restore", "backup_restore.py"),
]


def show_navigation():
    section_title(
        "Navigation",
        "Select a section to continue."
    )

    # Three buttons per row keeps navigation compact.
    for start in range(0, len(NAVIGATION), 3):
        columns = st.columns(3)
        items = NAVIGATION[start:start + 3]

        for index, item in enumerate(items):
            label, page_name, filename = item

            with columns[index]:
                button_label = label

                if st.session_state.current_page == page_name:
                    button_label = "✓ " + label

                if st.button(
                    button_label,
                    key=f"navigation_{page_name}",
                    use_container_width=True
                ):
                    st.session_state.current_page = page_name
                    st.rerun()


# ==================================================
# 7. OPEN THE SELECTED PAGE
# ==================================================

def open_selected_page():
    current_page = st.session_state.current_page

    if current_page == "Home":
        show_home_page()
        return

    selected_file = None

    for label, page_name, filename in NAVIGATION:
        if page_name == current_page:
            selected_file = filename
            break

    if not selected_file:
        st.session_state.current_page = "Home"
        st.rerun()
        return

    pages_folder = Path(__file__).resolve().parent / "pages"
    page_path = pages_folder / selected_file

    if not page_path.is_file():
        st.warning(
            f"The {current_page} page has not been created yet."
        )
        st.caption(f"Expected file: pages/{selected_file}")
        return

    # Run the selected page.
    try:
        runpy.run_path(
            str(page_path),
            run_name="__main__"
        )

    except Exception as error:
        st.error(f"Unable to open the {current_page} page.")
        st.exception(error)


# ==================================================
# 8. MAIN APPLICATION
# ==================================================

if not st.session_state.logged_in:
    show_authentication_page()

else:
    # User information and logout button
    user_columns = st.columns([3, 1])

    with user_columns[0]:
        st.caption(
            f"Signed in as: {st.session_state.username}"
        )

    with user_columns[1]:
        if st.button(
            "Log Out",
            key="logout_button",
            use_container_width=True
        ):
            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.username = ""
            st.session_state.current_page = "Home"
            st.rerun()

    st.divider()

    show_navigation()

    st.divider()

    open_selected_page()


# ==================================================
# 9. SHARED FOOTER
# ==================================================

render_footer()
