
import streamlit as st
import pandas as pd

from db_functions import (
    add_customer,
    get_customer,
    get_all_customer_balances,
    update_customer,
    get_customer_balance,
    get_all_invoices,
    get_all_payments,
    authenticate_user,
    delete_customer_with_records,
)

from ui_functions import apply_theme, page_title, section_title


apply_theme()
page_title(
    "Customers",
    "Manage customers, outstanding balances, bills, and payments."
)


def money(value):
    return f"Rs {float(value or 0):,.2f}"


def balance_value(customer_id, customers):
    result = get_customer_balance(customer_id)

    if isinstance(result, dict):
        return float(
            result.get(
                "outstanding_balance",
                result.get("balance", 0)
            ) or 0
        )

    if result is not None:
        return float(result or 0)

    for customer in customers:
        if customer.get("customer_id") == customer_id:
            return float(
                customer.get(
                    "outstanding_balance",
                    customer.get("balance", 0)
                ) or 0
            )

    return 0.0


def get_segment(balance, medium_limit, high_limit):
    if balance <= 0:
        return "No Outstanding"
    if balance <= medium_limit:
        return "Low Outstanding"
    if balance <= high_limit:
        return "Medium Outstanding"
    return "High Outstanding"


def load_customers():
    customers = get_all_customer_balances() or []

    for customer in customers:
        customer["total_sales"] = float(
            customer.get("total_sales", 0) or 0
        )
        customer["total_payments"] = float(
            customer.get("total_payments", 0) or 0
        )
        customer["outstanding_balance"] = float(
            customer.get(
                "outstanding_balance",
                customer.get("balance", 0)
            ) or 0
        )

    return customers


def get_logged_in_username():
    username = st.session_state.get("username")

    if username:
        return username

    for key in ("current_user", "user", "logged_in_user"):
        user = st.session_state.get(key)

        if isinstance(user, dict) and user.get("username"):
            return user["username"]

    return None


# ---------------------------------------------------------
# OUTSTANDING THRESHOLDS
# ---------------------------------------------------------

if "customer_medium_limit" not in st.session_state:
    st.session_state.customer_medium_limit = 25000.0

if "customer_high_limit" not in st.session_state:
    st.session_state.customer_high_limit = 50000.0

section_title(
    "Outstanding Categories",
    "Set the balance thresholds for customer segmentation."
)

with st.expander("⚙️ Adjust Outstanding Thresholds"):
    with st.form("customer_threshold_form"):
        medium_limit = st.number_input(
            "Low outstanding maximum (Rs)",
            min_value=0.0,
            value=float(st.session_state.customer_medium_limit),
            step=1000.0,
        )

        high_limit = st.number_input(
            "Medium outstanding maximum (Rs)",
            min_value=0.0,
            value=float(st.session_state.customer_high_limit),
            step=1000.0,
        )

        save_thresholds = st.form_submit_button(
            "Save Thresholds",
            use_container_width=True,
        )

        if save_thresholds:
            if high_limit <= medium_limit:
                st.error(
                    "The medium outstanding maximum must be greater "
                    "than the low outstanding maximum."
                )
            else:
                st.session_state.customer_medium_limit = medium_limit
                st.session_state.customer_high_limit = high_limit
                st.success("Thresholds updated.")
                st.rerun()

medium_limit = st.session_state.customer_medium_limit
high_limit = st.session_state.customer_high_limit

customers = load_customers()

for customer in customers:
    customer["segment"] = get_segment(
        customer["outstanding_balance"],
        medium_limit,
        high_limit,
    )


# ---------------------------------------------------------
# CUSTOMER KPI CARDS
# ---------------------------------------------------------

total_customers = len(customers)

high_count = sum(
    c["segment"] == "High Outstanding" for c in customers
)
medium_count = sum(
    c["segment"] == "Medium Outstanding" for c in customers
)
low_count = sum(
    c["segment"] == "Low Outstanding" for c in customers
)
no_due_count = sum(
    c["segment"] == "No Outstanding" for c in customers
)
total_outstanding = sum(
    c["outstanding_balance"] for c in customers
)

section_title("Customer Overview")

k1, k2, k3, k4 = st.columns(4)

k1.metric("Total Customers", total_customers)

with k2:
    st.metric("High Outstanding", high_count)
    st.markdown(
        """
        <div style="
            color:#DC2626;
            font-weight:800;
            font-size:15px;
            margin-top:-12px;
        ">🔴 DEFAULTER</div>
        """,
        unsafe_allow_html=True,
    )

k3.metric("Medium Outstanding", medium_count)
k4.metric("Total Outstanding", money(total_outstanding))

with st.expander("View Customer Category Counts"):
    a, b, c, d = st.columns(4)
    a.metric("No Outstanding", no_due_count)
    b.metric("Low Outstanding", low_count)
    c.metric("Medium Outstanding", medium_count)
    d.metric("High Outstanding", high_count)


# ---------------------------------------------------------
# ADD CUSTOMER
# ---------------------------------------------------------

section_title("Add Customer", "Register a new customer.")

with st.expander("➕ Add New Customer"):
    with st.form("add_customer_form", clear_on_submit=True):
        name = st.text_input("Customer Name *")
        phone = st.text_input("Phone Number")
        email = st.text_input("Email")
        address = st.text_area("Address")

        submitted = st.form_submit_button(
            "Save Customer",
            use_container_width=True,
        )

        if submitted:
            if not name.strip():
                st.error("Customer name is required.")
            else:
                try:
                    add_customer(
                        name.strip(),
                        phone.strip(),
                        email.strip(),
                        address.strip(),
                    )
                    st.success("Customer added successfully.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not add customer: {error}")


# ---------------------------------------------------------
# SEARCH, FILTER, AND COLOR-CODED DIRECTORY
# ---------------------------------------------------------

section_title(
    "Customer Directory",
    "Click one row in the table to open that customer's complete record."
)

search_text = st.text_input(
    "🔎 Search customers",
    placeholder="Search by name, customer ID, or phone number...",
)

segment_filter = st.selectbox(
    "Filter by category",
    [
        "All Categories",
        "No Outstanding",
        "Low Outstanding",
        "Medium Outstanding",
        "High Outstanding",
    ],
)

filtered_customers = customers.copy()

if search_text.strip():
    term = search_text.strip().lower()
    filtered_customers = [
        c for c in filtered_customers
        if term in str(c.get("customer_id", "")).lower()
        or term in str(c.get("name", "")).lower()
        or term in str(c.get("phone", "")).lower()
    ]

if segment_filter != "All Categories":
    filtered_customers = [
        c for c in filtered_customers
        if c["segment"] == segment_filter
    ]

if filtered_customers:
    table_rows = []

    for customer in filtered_customers:
        table_rows.append({
            "ID": customer.get("customer_id"),
            "Customer": customer.get("name", ""),
            "Phone": customer.get("phone", ""),
            "Email": customer.get("email", ""),
            "Total Sales": money(customer.get("total_sales")),
            "Payments": money(customer.get("total_payments")),
            "Outstanding": money(customer.get("outstanding_balance")),
            "Category": customer["segment"],
        })

    df = pd.DataFrame(table_rows)

    category_colors = {
        "No Outstanding": "#DDF5E3",
        "Low Outstanding": "#DCEBFF",
        "Medium Outstanding": "#FFF0CC",
        "High Outstanding": "#FDE2E2",
    }

    def color_category(row):
        background = category_colors.get(
            row["Category"], "#FFFFFF"
        )
        return [f"background-color: {background}"] * len(row)

    table_event = st.dataframe(
        df.style.apply(color_category, axis=1),
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="customer_directory_table",
    )

    selected_rows = table_event.selection.rows

    if selected_rows:
        selected_index = selected_rows[0]

        if selected_index < len(filtered_customers):
            st.session_state.selected_customer_id = (
                filtered_customers[selected_index]["customer_id"]
            )

    st.caption(
        "Category colors: green = no outstanding, blue = low, "
        "amber = medium, red = high outstanding."
    )
else:
    st.info("No customers match your search or selected category.")


# ---------------------------------------------------------
# SELECTED CUSTOMER: DETAILS AND HISTORY
# ---------------------------------------------------------

section_title(
    "Customer Record",
    "Select a row above to see bills, payments, and available actions."
)

selected_id = st.session_state.get("selected_customer_id")
selected_customer = None

if selected_id is not None:
    selected_customer = get_customer(selected_id)

if selected_customer:
    st.markdown("---")
    st.subheader(f'👤 {selected_customer.get("name", "Customer")}')

    outstanding = balance_value(selected_id, customers)

    selected_summary = next(
        (
            c for c in customers
            if c.get("customer_id") == selected_id
        ),
        {},
    )

    left, middle, right = st.columns(3)
    left.metric("Customer ID", selected_id)
    middle.metric("Outstanding Balance", money(outstanding))
    right.metric(
        "Total Sales",
        money(selected_summary.get("total_sales", 0)),
    )

    info_left, info_right = st.columns(2)

    with info_left:
        st.write(
            "**Phone:**",
            selected_customer.get("phone") or "Not provided",
        )
        st.write(
            "**Email:**",
            selected_customer.get("email") or "Not provided",
        )

    with info_right:
        st.write(
            "**Address:**",
            selected_customer.get("address") or "Not provided",
        )
        st.write(
            "**Category:**",
            get_segment(outstanding, medium_limit, high_limit),
        )

    # -----------------------------------------------------
    # INVOICE HISTORY
    # -----------------------------------------------------

    section_title("Bills & Invoices")

    try:
        invoices = get_all_invoices(
            customer_id=selected_id,
            include_void=True,
        ) or []

        if invoices:
            invoice_rows = []

            for invoice in invoices:
                invoice_rows.append({
                    "Invoice ID": invoice.get("invoice_id"),
                    "Date": invoice.get("invoice_date", ""),
                    "Type": invoice.get("invoice_type", "Invoice"),
                    "Products / Details": invoice.get("products", ""),
                    "Bill Amount": money(invoice.get("total_bill", 0)),
                    "Payment": money(invoice.get("payment_given", 0)),
                    "Balance": money(invoice.get("net_balance", 0)),
                    "Status": invoice.get("status", "active"),
                })

            st.dataframe(
                pd.DataFrame(invoice_rows),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No bills or invoices recorded for this customer.")

    except Exception as error:
        st.error(f"Could not load invoice history: {error}")

    # -----------------------------------------------------
    # PAYMENT HISTORY
    # -----------------------------------------------------

    section_title("Payment History")

    try:
        payments = get_all_payments(
            customer_id=selected_id,
            include_void=True,
        ) or []

        if payments:
            payment_rows = []

            for payment in payments:
                payment_rows.append({
                    "Payment ID": payment.get("payment_id"),
                    "Date": payment.get("payment_date", ""),
                    "Amount": money(payment.get("amount", 0)),
                    "Status": payment.get("status", "active"),
                    "Notes": payment.get("notes", ""),
                })

            st.dataframe(
                pd.DataFrame(payment_rows),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No payments recorded for this customer.")

    except Exception as error:
        st.error(f"Could not load payment history: {error}")

    # -----------------------------------------------------
    # CUSTOMER ACTIONS
    # -----------------------------------------------------

    section_title("Customer Actions")

    action_left, action_right = st.columns(2)

    if "customer_action_id" not in st.session_state:
        st.session_state.customer_action_id = None

    if st.session_state.get("action_customer_id") != selected_id:
        st.session_state.action_customer_id = selected_id
        st.session_state.customer_action_id = None

    with action_left:
        if st.button(
            "✏️ Update Customer",
            use_container_width=True,
            key="open_customer_update",
        ):
            st.session_state.customer_action_id = "update"

    with action_right:
        if st.button(
            "🗑️ Delete Customer",
            use_container_width=True,
            key="open_customer_delete",
        ):
            st.session_state.customer_action_id = "delete"

    action = st.session_state.customer_action_id

    # -----------------------------------------------------
    # UPDATE CUSTOMER FORM
    # -----------------------------------------------------

    if action == "update":
        st.subheader("✏️ Update Customer Details")

        with st.form(f"edit_customer_{selected_id}"):
            new_name = st.text_input(
                "Customer Name *",
                value=selected_customer.get("name") or "",
            )
            new_phone = st.text_input(
                "Phone Number",
                value=selected_customer.get("phone") or "",
            )
            new_email = st.text_input(
                "Email",
                value=selected_customer.get("email") or "",
            )
            new_address = st.text_area(
                "Address",
                value=selected_customer.get("address") or "",
            )

            save_changes = st.form_submit_button(
                "Save Changes",
                use_container_width=True,
            )

            if save_changes:
                if not new_name.strip():
                    st.error("Customer name is required.")
                else:
                    try:
                        updated = update_customer(
                            selected_id,
                            new_name.strip(),
                            new_phone.strip(),
                            new_email.strip(),
                            new_address.strip(),
                        )

                        if updated:
                            st.success("Customer information updated.")
                            st.session_state.customer_action_id = None
                            st.rerun()
                        else:
                            st.warning("No changes were saved.")

                    except Exception as error:
                        st.error(f"Could not update customer: {error}")

    # -----------------------------------------------------
    # PASSWORD-PROTECTED PERMANENT DELETION
    # -----------------------------------------------------

    elif action == "delete":
        st.subheader("🗑️ Delete Customer Permanently")

        if abs(outstanding) > 0.005:
            st.error(
                f"Deletion blocked. Outstanding balance is "
                f"{money(outstanding)}. The balance must be Rs 0.00."
            )
        else:
            st.success("Outstanding balance is Rs 0.00.")

            st.warning(
                "PERMANENT DELETION: This will delete this customer, "
                "all their invoices, all their payments, and their "
                "transaction history. This action cannot be undone. "
                "Back up the database before proceeding."
            )

            logged_in_username = get_logged_in_username()

            if not logged_in_username:
                st.error(
                    "Your logged-in username was not found in the session. "
                    "Please log out and log in again before deleting."
                )
            else:
                st.info(
                    f"Confirm your account password for "
                    f"'{logged_in_username}' to authorize deletion."
                )

                confirm_delete = st.checkbox(
                    "I understand that all financial records for this "
                    "customer will be permanently deleted.",
                    key=f"confirm_delete_{selected_id}",
                )

                with st.form(f"delete_customer_form_{selected_id}"):
                    delete_password = st.text_input(
                        "Your Account Password",
                        type="password",
                    )

                    delete_submitted = st.form_submit_button(
                        "Permanently Delete Customer and All Records",
                        use_container_width=True,
                    )

                if delete_submitted:
                    if not confirm_delete:
                        st.error(
                            "Please confirm that you understand "
                            "the consequences of permanent deletion."
                        )

                    elif not delete_password:
                        st.error("Enter your account password.")

                    else:
                        try:
                            # Verify the logged-in user's password.
                            authenticated_user = authenticate_user(
                                logged_in_username,
                                delete_password,
                            )

                            if not authenticated_user:
                                st.error(
                                    "Incorrect account password. "
                                    "Nothing has been deleted."
                                )

                            else:
                                # Recheck the balance immediately before
                                # deletion to avoid relying on stale UI data.
                                fresh_balance = get_customer_balance(
                                    selected_id
                                )

                                if fresh_balance is None:
                                    st.error(
                                        "This customer no longer exists."
                                    )

                                elif abs(
                                    float(
                                        fresh_balance.get(
                                            "outstanding_balance", 0
                                        ) or 0
                                    )
                                ) > 0.005:
                                    st.error(
                                        "Deletion blocked because the "
                                        "customer's balance is no longer "
                                        "zero. Refresh and review the "
                                        "latest transactions."
                                    )

                                else:
                                    deleted = delete_customer_with_records(
                                        selected_id
                                    )

                                    if deleted:
                                        st.session_state.customer_action_id = None
                                        st.session_state.selected_customer_id = None
                                        st.session_state.action_customer_id = None

                                        st.success(
                                            "Customer and linked financial "
                                            "records were permanently deleted."
                                        )
                                        st.rerun()

                                    else:
                                        st.error(
                                            "The customer could not be "
                                            "deleted. No successful deletion "
                                            "was reported."
                                        )

                        except Exception as error:
                            st.error(
                                "Deletion failed. The database transaction "
                                f"should be rolled back. Details: {error}"
                            )

elif customers:
    st.info(
        "Click a customer row in the directory above to open their "
        "complete record and transaction history."
    )
