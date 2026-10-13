
import streamlit as st
from html import escape


# =========================================================
# MK AGRO - DESIGN SYSTEM
# =========================================================

PRIMARY_GREEN = "#198754"
DARK_GREEN = "#146C43"
LIGHT_GREEN = "#E8F5E9"
BACKGROUND = "#F4FBF5"
TEXT = "#1F2937"
MUTED = "#64748B"
BORDER = "#D1D5DB"
WHITE = "#FFFFFF"
DANGER = "#DC3545"
WARNING = "#F59E0B"
INFO = "#0D6EFD"


# =========================================================
# PAGE CONFIGURATION
# Call this before displaying other Streamlit elements.
# =========================================================

def configure_page():
    st.set_page_config(
        page_title="MK Agro | Management System",
        page_icon="🌱",
        layout="wide",
        initial_sidebar_state="collapsed"
    )


# =========================================================
# GLOBAL THEME AND CSS
# Call apply_theme() on every page render.
# =========================================================

def apply_theme():
    st.markdown(
        f"""
        <style>
        /* Main application */
        .stApp {{
            background-color: {BACKGROUND};
            color: {TEXT};
        }}

        [data-testid="stHeader"] {{
            background: transparent;
        }}

        .main .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            max-width: 1450px;
        }}

        /* Text */
        h1, h2, h3, h4 {{
            color: {DARK_GREEN} !important;
            font-weight: 700 !important;
        }}

        p, label, li {{
            color: {TEXT};
        }}

        /* Buttons */
        .stButton > button,
        .stDownloadButton > button,
        .stFormSubmitButton > button {{
            background-color: {PRIMARY_GREEN};
            color: {WHITE};
            border: 1px solid {PRIMARY_GREEN};
            border-radius: 9px;
            padding: 0.55rem 1rem;
            font-weight: 600;
            transition: all 0.2s ease-in-out;
            min-height: 2.5rem;
        }}

        .stButton > button:hover,
        .stDownloadButton > button:hover,
        .stFormSubmitButton > button:hover {{
            background-color: {DARK_GREEN};
            color: {WHITE};
            border-color: {DARK_GREEN};
            transform: translateY(-2px);
            box-shadow: 0 4px 10px rgba(20, 108, 67, 0.18);
        }}

        .stButton > button:active,
        .stDownloadButton > button:active {{
            transform: translateY(0);
        }}

        .stButton > button:focus-visible,
        .stDownloadButton > button:focus-visible {{
            outline: 2px solid {DARK_GREEN};
            outline-offset: 3px;
        }}

        /* Inputs */
        .stTextInput input,
        .stNumberInput input,
        .stDateInput input,
        .stTextArea textarea {{
            border: 1px solid {BORDER};
            border-radius: 8px;
            background-color: {WHITE};
            color: {TEXT};
        }}

        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stDateInput input:focus,
        .stTextArea textarea:focus {{
            border-color: {PRIMARY_GREEN};
            box-shadow: 0 0 0 2px rgba(25, 135, 84, 0.12);
        }}

        /* Select boxes */
        [data-testid="stSelectbox"] > div > div,
        [data-testid="stMultiSelect"] > div > div {{
            border-radius: 8px;
        }}

        /* Forms and bordered containers */
        [data-testid="stForm"],
        [data-testid="stVerticalBlockBorderWrapper"] {{
            border-radius: 12px;
        }}

        [data-testid="stForm"] {{
            background-color: {WHITE};
            padding: 1rem;
            border: 1px solid {BORDER};
        }}

        /* Expanders */
        [data-testid="stExpander"] {{
            background-color: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 10px;
            margin-bottom: 0.5rem;
            transition: border-color 0.2s ease;
        }}

        [data-testid="stExpander"]:hover {{
            border-color: {PRIMARY_GREEN};
        }}

        [data-testid="stExpander"] summary {{
            font-weight: 600;
        }}

        /* Data tables */
        [data-testid="stDataFrame"],
        [data-testid="stTable"] {{
            border: 1px solid {BORDER};
            border-radius: 10px;
            overflow: hidden;
        }}

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
        }}

        .stTabs [data-baseweb="tab"] {{
            border-radius: 8px;
            padding: 0.5rem 1rem;
        }}

        .stTabs [aria-selected="true"] {{
            color: {DARK_GREEN} !important;
            border-bottom-color: {PRIMARY_GREEN} !important;
        }}

        /* Alerts */
        [data-testid="stAlert"] {{
            border-radius: 10px;
        }}

        /* KPI cards */
        .mk-kpi {{
            background: {WHITE};
            border: 1px solid {BORDER};
            border-left: 5px solid {PRIMARY_GREEN};
            border-radius: 12px;
            padding: 18px;
            min-height: 125px;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.025);
            transition: transform 0.2s ease,
                        box-shadow 0.2s ease,
                        border-color 0.2s ease;
            overflow-wrap: anywhere;
        }}

        .mk-kpi:hover {{
            transform: translateY(-3px);
            box-shadow: 0 7px 18px rgba(20, 108, 67, 0.10);
            border-color: {PRIMARY_GREEN};
        }}

        .mk-kpi-label {{
            color: {MUTED};
            font-size: 0.88rem;
            margin-bottom: 8px;
            font-weight: 500;
        }}

        .mk-kpi-value {{
            color: {DARK_GREEN};
            font-size: clamp(1.25rem, 2vw, 1.8rem);
            font-weight: 750;
            line-height: 1.3;
        }}

        .mk-kpi-caption {{
            color: {MUTED};
            font-size: 0.78rem;
            margin-top: 7px;
        }}

        /* Section heading */
        .mk-section {{
            border-bottom: 2px solid {LIGHT_GREEN};
            padding-bottom: 9px;
            margin-top: 12px;
            margin-bottom: 18px;
        }}

        .mk-section-title {{
            color: {DARK_GREEN};
            font-size: 1.35rem;
            font-weight: 750;
            margin: 0;
        }}

        .mk-section-caption {{
            color: {MUTED};
            font-size: 0.9rem;
            margin-top: 5px;
        }}

        /* Page banner */
        .mk-page-banner {{
            background: linear-gradient(
                115deg, {DARK_GREEN}, {PRIMARY_GREEN}
            );
            color: {WHITE};
            padding: 24px;
            border-radius: 14px;
            margin-bottom: 22px;
            box-shadow: 0 5px 15px rgba(20, 108, 67, 0.12);
        }}

        .mk-page-title {{
            color: {WHITE} !important;
            font-size: clamp(1.5rem, 3vw, 2.1rem);
            font-weight: 800;
            margin: 0;
        }}

        .mk-page-subtitle {{
            color: #E8F5E9 !important;
            margin-top: 8px;
            font-size: 0.95rem;
        }}

        /* Information cards */
        .mk-info-card {{
            background: {WHITE};
            border: 1px solid {BORDER};
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 10px;
            transition: transform 0.2s ease,
                        box-shadow 0.2s ease;
        }}

        .mk-info-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.06);
        }}

        /* Status badges */
        .mk-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 0.78rem;
            font-weight: 700;
        }}

        .mk-badge-success {{
            background: {LIGHT_GREEN};
            color: {DARK_GREEN};
        }}

        .mk-badge-danger {{
            background: #FDECEC;
            color: #B42318;
        }}

        .mk-badge-warning {{
            background: #FFF4D6;
            color: #92400E;
        }}

        .mk-badge-info {{
            background: #E8F1FF;
            color: #174EA6;
        }}

        /* Footer */
        .mk-footer {{
            margin-top: 36px;
            padding: 18px 8px 8px;
            border-top: 1px solid {BORDER};
            text-align: center;
            color: {MUTED};
            font-size: 0.85rem;
        }}

        .mk-footer strong {{
            color: {DARK_GREEN};
        }}

        /* Mobile responsiveness */
        @media (max-width: 640px) {{
            .main .block-container {{
                padding: 1rem 0.8rem 1.5rem;
            }}

            .mk-page-banner {{
                padding: 18px;
                border-radius: 10px;
            }}

            .mk-kpi {{
                padding: 13px;
                min-height: 105px;
            }}

            .stButton > button,
            .stDownloadButton > button,
            .stFormSubmitButton > button {{
                min-height: 2.7rem;
            }}
        }}

        /* Respect accessibility settings */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                transition: none !important;
                animation: none !important;
                scroll-behavior: auto !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# APPLICATION HEADER
# =========================================================

def render_header(
    title="MK Agro",
    subtitle="Customer & Payment Management System"
):
    st.markdown(
        f"""
        <div class="mk-page-banner">
            <div class="mk-page-title">
                🌱 {escape(str(title))}
            </div>
            <div class="mk-page-subtitle">
                {escape(str(subtitle))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# PAGE TITLES AND SECTION HEADINGS
# =========================================================

def page_title(title, subtitle=""):
    st.title(title)

    if subtitle:
        st.caption(subtitle)


def section_title(title, subtitle=""):
    caption_html = ""

    if subtitle:
        caption_html = (
            '<div class="mk-section-caption">'
            + escape(str(subtitle))
            + '</div>'
        )

    st.markdown(
        f"""
        <div class="mk-section">
            <div class="mk-section-title">
                {escape(str(title))}
            </div>
            {caption_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def show_section_title(title, subtitle=""):
    """Alias for pages using the older function name."""
    section_title(title, subtitle)


# =========================================================
# KPI CARDS
# =========================================================

def kpi_card(
    title,
    value,
    caption="",
    color=PRIMARY_GREEN
):
    caption_html = ""

    if caption:
        caption_html = (
            '<div class="mk-kpi-caption">'
            + escape(str(caption))
            + '</div>'
        )

    allowed_colors = {
        PRIMARY_GREEN,
        DARK_GREEN,
        DANGER,
        WARNING,
        INFO
    }

    if color not in allowed_colors:
        color = PRIMARY_GREEN

    st.markdown(
        f"""
        <div class="mk-kpi"
             style="border-left-color: {color};">
            <div class="mk-kpi-label">
                {escape(str(title))}
            </div>
            <div class="mk-kpi-value"
                 style="color: {color};">
                {escape(str(value))}
            </div>
            {caption_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def show_kpis(items, columns=4):
    """
    Display multiple KPI cards.

    Example:
    show_kpis([
        {"title": "Customers", "value": "120"},
        {"title": "Sales", "value": "Rs 500,000"},
    ])
    """
    if not items:
        return

    columns = max(1, min(int(columns), len(items)))
    cols = st.columns(columns)

    for index, item in enumerate(items):
        with cols[index % columns]:
            kpi_card(
                title=item.get("title", ""),
                value=item.get("value", ""),
                caption=item.get("caption", ""),
                color=item.get("color", PRIMARY_GREEN)
            )


# =========================================================
# INFORMATION AND STATUS CARDS
# =========================================================

def info_card(title, description="", icon="ℹ️"):
    st.markdown(
        f"""
        <div class="mk-info-card">
            <div style="font-weight:700; color:{DARK_GREEN};">
                {escape(str(icon))} {escape(str(title))}
            </div>
            <div style="color:{MUTED}; margin-top:6px;">
                {escape(str(description))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def status_badge(text, status="success"):
    classes = {
        "success": "mk-badge-success",
        "danger": "mk-badge-danger",
        "warning": "mk-badge-warning",
        "info": "mk-badge-info"
    }

    badge_class = classes.get(status, "mk-badge-info")

    st.markdown(
        f'<span class="mk-badge {badge_class}">'
        f'{escape(str(text))}</span>',
        unsafe_allow_html=True
    )


# =========================================================
# REUSABLE BUTTONS
# =========================================================

def action_button(
    label,
    key,
    help_text=None,
    type="primary",
    use_container_width=True,
    disabled=False
):
    """
    Render a real Streamlit button.
    Returns True when clicked.
    """
    return st.button(
        label,
        key=key,
        help=help_text,
        type=type,
        use_container_width=use_container_width,
        disabled=disabled
    )


def success_button(label, key, help_text=None):
    return action_button(label, key, help_text)


def secondary_button(label, key, help_text=None):
    return action_button(
        label,
        key,
        help_text,
        type="secondary"
    )


# =========================================================
# FORMS AND EXPANDERS
# =========================================================

def open_form(key, clear_on_submit=False, border=True):
    """
    Use with a context manager:

    with open_form("customer_form") as form:
        ...
    """
    return st.form(
        key=key,
        clear_on_submit=clear_on_submit,
        border=border
    )


def open_expander(label, expanded=False, icon=None):
    """
    Use with a context manager:

    with open_expander("Customer details"):
        ...
    """
    return st.expander(
        label,
        expanded=expanded,
        icon=icon
    )


# =========================================================
# CONTAINERS AND COLUMNS
# =========================================================

def open_container(border=False, key=None):
    return st.container(
        border=border,
        key=key
    )


def make_columns(specification, gap="medium"):
    return st.columns(
        specification,
        gap=gap
    )


# =========================================================
# REUSABLE NOTIFICATIONS
# =========================================================

def show_success(message):
    st.success(message)


def show_error(message):
    st.error(message)


def show_warning(message):
    st.warning(message)


def show_info(message):
    st.info(message)


def show_empty_state(
    message="No records found.",
    icon="📭"
):
    st.info(f"{icon} {message}")


# =========================================================
# REUSABLE TABLES
# =========================================================

def show_table(data, height=400, hide_index=True):
    """
    Display a pandas DataFrame or a compatible dataset.
    """
    if data is None:
        show_empty_state()
        return

    if hasattr(data, "empty") and data.empty:
        show_empty_state()
        return

    st.dataframe(
        data,
        use_container_width=True,
        height=height,
        hide_index=hide_index
    )


# =========================================================
# FOOTER
# =========================================================

def render_footer():
    st.markdown(
        f"""
        <div class="mk-footer">
            <strong>🌱 MK Agro</strong><br>
            Customer & Payment Management System<br>
            <span>Simple records. Better business management.</span>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# STANDARD PAGE SETUP
# =========================================================

def setup_page(
    title="MK Agro",
    subtitle="Customer & Payment Management System",
    show_banner=True,
    show_footer=True
):
    """
    Call at the start of a page render.
    Do not call configure_page() here because Streamlit
    requires set_page_config before other Streamlit commands.
    """
    apply_theme()

    if show_banner:
        render_header(title, subtitle)

    # The footer is rendered separately at the end of each page.
    # This function accepts show_footer for compatibility.
    if show_footer:
        pass


# =========================================================
# APPLICATION INITIALIZATION
# =========================================================

if __name__ == "__main__":
    configure_page()
    apply_theme()
    render_header(
        "MK Agro",
        "UI design system preview"
    )

    section_title(
        "Dashboard Preview",
        "Reusable components for all application pages"
    )

    cols = st.columns(4)

    with cols[0]:
        kpi_card("Total Customers", "120", "All registered customers")

    with cols[1]:
        kpi_card(
            "Total Sales",
            "Rs 2.4M",
            "Illustrative amount",
            PRIMARY_GREEN
        )

    with cols[2]:
        kpi_card(
            "Outstanding Dues",
            "Rs 450K",
            "Illustrative amount",
            DANGER
        )

    with cols[3]:
        kpi_card(
            "Payments Received",
            "Rs 1.8M",
            "Illustrative amount",
            INFO
        )

    section_title("Interactive Components")

    if action_button("Test Button", "preview_test_button"):
        show_success("The button is working!")

    with open_expander("Test Expander"):
        st.write("Expanders use the same global theme.")

    with open_form("preview_form"):
        st.text_input("Customer name")
        st.form_submit_button("Submit test")

    render_footer()
