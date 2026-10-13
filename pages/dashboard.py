import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date, timedelta
from calendar import monthrange

from db_functions import (
    get_all_customers,
    get_all_invoices,
    get_all_payments,
    get_customer_balance,
)

from ui_functions import apply_theme, page_title, section_title


# =========================================================
# SETTINGS
# =========================================================

PRIMARY_GREEN = "#198754"
DARK_GREEN = "#146C43"

# Keep these aligned with the segmentation used in customer.py.
MEDIUM_OUTSTANDING = 25000
HIGH_OUTSTANDING = 50000

ALERT_AGE_DAYS = 30


# =========================================================
# HELPERS
# =========================================================

def money(value):
    return f"Rs {float(value or 0):,.0f}"


def as_date(value):
    if not value:
        return None

    try:
        return pd.to_datetime(value).date()
    except (ValueError, TypeError):
        return None


def balance_from_result(result):
    """Support the balance dictionary returned by db_functions.py."""

    if result is None:
        return 0.0

    if isinstance(result, (int, float)):
        return float(result)

    if isinstance(result, dict):
        for key in (
            "outstanding_balance",
            "balance",
            "net_balance",
            "current_balance",
            "outstanding",
        ):
            if result.get(key) is not None:
                return float(result[key] or 0)

        if (
            result.get("total_sales") is not None
            and result.get("total_payments") is not None
        ):
            return round(
                float(result["total_sales"] or 0)
                - float(result["total_payments"] or 0),
                2,
            )

    return 0.0


def get_date_range(period, selected_day, selected_month,
                   selected_year, custom_range):
    """Return inclusive start and end dates."""

    today = date.today()

    if period == "All Time":
        return None, None

    if period == "Today":
        return today, today

    if period == "Yesterday":
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday

    if period == "This Week":
        start = today - timedelta(days=today.weekday())
        return start, today

    if period == "Last 7 Days":
        return today - timedelta(days=6), today

    if period == "This Month":
        return today.replace(day=1), today

    if period == "Last Month":
        first_this_month = today.replace(day=1)
        last_day_previous_month = first_this_month - timedelta(days=1)
        first_previous_month = last_day_previous_month.replace(day=1)
        return first_previous_month, last_day_previous_month

    if period == "Selected Day":
        return selected_day, selected_day

    if period == "Selected Month":
        year, month = selected_month
        last_day = monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

    if period == "Selected Year":
        return date(selected_year, 1, 1), date(selected_year, 12, 31)

    if period == "Custom Date Range":
        if custom_range and len(custom_range) == 2:
            return custom_range[0], custom_range[1]
        return today, today

    return None, None


def filter_by_dates(records, date_key, start_date, end_date):
    filtered = []

    for record in records:
        record_date = as_date(record.get(date_key))

        if record_date is None:
            continue

        if start_date and record_date < start_date:
            continue

        if end_date and record_date > end_date:
            continue

        filtered.append(record)

    return filtered


def segment_balance(balance):
    if balance > HIGH_OUTSTANDING:
        return "High"
    if balance > MEDIUM_OUTSTANDING:
        return "Medium"
    if balance > 0:
        return "Low"
    return "Clear"


def responsive_chart(fig, height=350):
    fig.update_layout(
        height=height,
        autosize=True,
        margin=dict(l=10, r=10, t=45, b=10),
        font=dict(size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
    )

    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "responsive": True,
            "displaylogo": False,
            "scrollZoom": False,
        },
    )


# =========================================================
# LOAD DATA
# =========================================================

def load_dashboard_data():
    customers = get_all_customers() or []

    invoices = get_all_invoices(
        invoice_type="sale",
        include_void=False,
    ) or []

    payments = get_all_payments(
        include_void=False,
    ) or []

    return customers, invoices, payments


# =========================================================
# DASHBOARD
# =========================================================

def show_dashboard_page():
    apply_theme()

    page_title(
        "Business Dashboard",
        "A clear view of MK Agro sales, collections, and customer outstanding.",
    )

    try:
        customers, all_sales, all_payments = load_dashboard_data()

    except Exception as error:
        st.error(f"Could not load dashboard data: {error}")
        st.info(
            "Check db_functions.py and confirm the database is available."
        )
        return

    today = date.today()

    # -----------------------------------------------------
    # DATE FILTERS
    # -----------------------------------------------------

    section_title(
        "Reporting Period",
        "Choose a period to filter sales, payments, and charts.",
    )

    period_options = [
        "This Month",
        "Today",
        "Yesterday",
        "This Week",
        "Last 7 Days",
        "Last Month",
        "All Time",
        "Selected Day",
        "Selected Month",
        "Selected Year",
        "Custom Date Range",
    ]

    period = st.selectbox(
        "Time period",
        period_options,
        index=0,
        key="dashboard_period",
    )

    selected_day = today
    selected_month = (today.year, today.month)
    selected_year = today.year
    custom_range = (today, today)

    if period == "Selected Day":
        selected_day = st.date_input(
            "Choose a day",
            value=today,
            key="dashboard_selected_day",
        )

    elif period == "Selected Month":
        col1, col2 = st.columns(2)

        with col1:
            month_name = st.selectbox(
                "Month",
                [
                    "January", "February", "March", "April",
                    "May", "June", "July", "August",
                    "September", "October", "November", "December",
                ],
                index=today.month - 1,
                key="dashboard_month",
            )

        with col2:
            selected_year = st.number_input(
                "Year",
                min_value=2000,
                max_value=2100,
                value=today.year,
                step=1,
                key="dashboard_month_year",
            )

        selected_month = (
            int(selected_year),
            [
                "January", "February", "March", "April",
                "May", "June", "July", "August",
                "September", "October", "November", "December",
            ].index(month_name) + 1,
        )

    elif period == "Selected Year":
        selected_year = st.number_input(
            "Choose year",
            min_value=2000,
            max_value=2100,
            value=today.year,
            step=1,
            key="dashboard_year",
        )

    elif period == "Custom Date Range":
        custom_range = st.date_input(
            "Choose start and end dates",
            value=(today - timedelta(days=29), today),
            key="dashboard_custom_range",
        )

        if not isinstance(custom_range, (tuple, list)):
            custom_range = (custom_range, custom_range)

        if len(custom_range) == 1:
            custom_range = (custom_range[0], custom_range[0])

        if len(custom_range) == 2 and custom_range[0] > custom_range[1]:
            custom_range = (custom_range[1], custom_range[0])

    start_date, end_date = get_date_range(
        period,
        selected_day,
        selected_month,
        int(selected_year),
        custom_range,
    )

    if start_date and end_date:
        st.caption(
            f"Showing transactions from "
            f"{start_date.strftime('%d %b %Y')} to "
            f"{end_date.strftime('%d %b %Y')}."
        )
    else:
        st.caption("Showing all available transaction history.")

    # -----------------------------------------------------
    # FILTER TRANSACTIONS
    # -----------------------------------------------------

    sales = filter_by_dates(
        all_sales,
        "invoice_date",
        start_date,
        end_date,
    )

    payments = filter_by_dates(
        all_payments,
        "payment_date",
        start_date,
        end_date,
    )

    total_sales = sum(
        float(item.get("total_bill", 0) or 0)
        for item in sales
    )

    total_payments = sum(
        float(item.get("amount", 0) or 0)
        for item in payments
    )

    sale_count = len(sales)
    payment_count = len(payments)
    total_customers = len(customers)

    # -----------------------------------------------------
    # CURRENT OUTSTANDING - NOT DATE FILTERED
    # -----------------------------------------------------

    customer_balances = []

    for customer in customers:
        customer_id = customer.get("customer_id")

        try:
            balance_result = get_customer_balance(customer_id)
            balance = balance_from_result(balance_result)
        except Exception:
            balance = 0.0

        customer_balances.append({
            "customer_id": customer_id,
            "Customer": customer.get("name", "Unknown"),
            "Phone": customer.get("phone", "") or "—",
            "Outstanding": round(balance, 2),
            "Segment": segment_balance(balance),
        })

    balance_df = pd.DataFrame(customer_balances)

    if balance_df.empty:
        total_outstanding = 0.0
    else:
        total_outstanding = float(
            balance_df["Outstanding"].clip(lower=0).sum()
        )

    # -----------------------------------------------------
    # KPI CARDS
    # -----------------------------------------------------

    section_title(
        "Business Overview",
        "Sales and collections follow the selected period. "
        "Outstanding is the current balance across all customers.",
    )

    # Two cards per row are easier to read on phone screens.
    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "👥 Total Customers",
            f"{total_customers:,}",
        )

    with col2:
        st.metric(
            "🧾 Total Sales",
            money(total_sales),
            help=f"{sale_count:,} sale invoices in this period.",
        )

    col3, col4 = st.columns(2)

    with col3:
        st.metric(
            "💰 Payments Received",
            money(total_payments),
            help=f"{payment_count:,} payment records in this period.",
        )

    with col4:
        st.metric(
            "⏳ Total Outstanding",
            money(total_outstanding),
            help="Current outstanding balance; not affected by the date filter.",
        )

    st.markdown("---")

    # -----------------------------------------------------
    # CHART DATA
    # -----------------------------------------------------

    section_title(
        "Sales & Collection Trends",
        "Explore how sales and payments change during the selected period.",
    )

    if sales or payments:
        daily_data = {}

        for item in sales:
            transaction_date = as_date(item.get("invoice_date"))

            if transaction_date:
                daily_data.setdefault(
                    transaction_date,
                    {"Date": transaction_date, "Sales": 0, "Payments": 0},
                )
                daily_data[transaction_date]["Sales"] += float(
                    item.get("total_bill", 0) or 0
                )

        for item in payments:
            transaction_date = as_date(item.get("payment_date"))

            if transaction_date:
                daily_data.setdefault(
                    transaction_date,
                    {"Date": transaction_date, "Sales": 0, "Payments": 0},
                )
                daily_data[transaction_date]["Payments"] += float(
                    item.get("amount", 0) or 0
                )

        trend_df = pd.DataFrame(list(daily_data.values()))

        if not trend_df.empty:
            trend_df = trend_df.sort_values("Date")

            trend_long = trend_df.melt(
                id_vars=["Date"],
                value_vars=["Sales", "Payments"],
                var_name="Transaction",
                value_name="Amount",
            )

            fig = px.line(
                trend_long,
                x="Date",
                y="Amount",
                color="Transaction",
                markers=True,
                title="Daily Sales vs Payments Received",
                color_discrete_map={
                    "Sales": PRIMARY_GREEN,
                    "Payments": "#3C91E6",
                },
            )

            fig.update_traces(
                hovertemplate="%{x|%d %b %Y}<br>Rs %{y:,.0f}<extra></extra>"
            )

            responsive_chart(fig, height=340)

    else:
        st.info("No sales or payments were recorded during this period.")

    # -----------------------------------------------------
    # SALES AND PAYMENTS COMPARISON
    # -----------------------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        comparison_df = pd.DataFrame({
            "Type": ["Sales", "Payments Received"],
            "Amount": [total_sales, total_payments],
        })

        fig = px.bar(
            comparison_df,
            x="Type",
            y="Amount",
            title="Sales vs Collections",
            color="Type",
            color_discrete_map={
                "Sales": PRIMARY_GREEN,
                "Payments Received": "#3C91E6",
            },
        )

        fig.update_layout(showlegend=False)
        responsive_chart(fig, height=300)

    with col2:
        if not balance_df.empty:
            segment_df = (
                balance_df[balance_df["Outstanding"] > 0]
                .groupby("Segment", as_index=False)["Outstanding"]
                .sum()
            )

            segment_order = ["Low", "Medium", "High"]
            segment_df["Segment"] = pd.Categorical(
                segment_df["Segment"],
                categories=segment_order,
                ordered=True,
            )
            segment_df = segment_df.sort_values("Segment")

            fig = px.pie(
                segment_df,
                names="Segment",
                values="Outstanding",
                title="Outstanding by Risk Segment",
                hole=0.45,
                color="Segment",
                color_discrete_map={
                    "Low": "#73C69A",
                    "Medium": "#F4C95D",
                    "High": "#E76F51",
                },
            )

            fig.update_traces(
                textposition="inside",
                textinfo="percent",
                hovertemplate="%{label}<br>Rs %{value:,.0f}<extra></extra>",
            )

            responsive_chart(fig, height=300)

    # -----------------------------------------------------
    # TOP CUSTOMERS BY OUTSTANDING
    # -----------------------------------------------------

    st.markdown("---")

    section_title(
        "Customers with Highest Outstanding",
        "Review the customers who currently owe the most.",
    )

    if not balance_df.empty:
        owing_df = balance_df[
            balance_df["Outstanding"] > 0
        ].sort_values(
            "Outstanding",
            ascending=False,
        ).head(10)

        if not owing_df.empty:
            fig = px.bar(
                owing_df.sort_values("Outstanding"),
                x="Outstanding",
                y="Customer",
                orientation="h",
                color="Segment",
                title="Top 10 Customers by Outstanding",
                color_discrete_map={
                    "Low": "#73C69A",
                    "Medium": "#F4C95D",
                    "High": "#E76F51",
                    "Clear": "#D1D5DB",
                },
                hover_data=["Phone"],
            )

            fig.update_layout(
                yaxis_title="Customer",
                xaxis_title="Outstanding (Rs)",
                showlegend=True,
            )

            fig.update_xaxes(
                tickformat=",",
            )

            responsive_chart(fig, height=400)

            st.dataframe(
                owing_df.rename(columns={
                    "Customer": "Customer Name",
                    "Phone": "Phone Number",
                    "Outstanding": "Outstanding (Rs)",
                    "Segment": "Risk Segment",
                }),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("Excellent! No customer currently has an outstanding balance.")
    else:
        st.info("Customer balance information is not available.")

    # -----------------------------------------------------
    # OVERDUE CUSTOMER FOLLOW-UP
    # -----------------------------------------------------

    st.markdown("---")

    section_title(
        "⚠️ Outstanding Follow-up",
        f"Customers with outstanding above Rs {MEDIUM_OUTSTANDING:,.0f} "
        f"and an active sale dated more than {ALERT_AGE_DAYS} days ago.",
    )

    cutoff_date = today - timedelta(days=ALERT_AGE_DAYS)

    # Use all active sales, not only the selected reporting period.
    # A current balance is combined with the age of the oldest active sale.
    oldest_sale_dates = {}

    for invoice in all_sales:
        customer_id = invoice.get("customer_id")
        sale_date = as_date(invoice.get("invoice_date"))

        if customer_id is None or sale_date is None:
            continue

        if sale_date > cutoff_date:
            continue

        previous_oldest = oldest_sale_dates.get(customer_id)

        if previous_oldest is None or sale_date < previous_oldest:
            oldest_sale_dates[customer_id] = sale_date

    follow_up_rows = []

    for row in customer_balances:
        customer_id = row["customer_id"]
        balance = row["Outstanding"]
        oldest_sale = oldest_sale_dates.get(customer_id)

        if balance <= MEDIUM_OUTSTANDING or oldest_sale is None:
            continue

        age_days = (today - oldest_sale).days

        follow_up_rows.append({
            "Customer": row["Customer"],
            "Phone": row["Phone"],
            "Outstanding (Rs)": balance,
            "Segment": segment_balance(balance),
            "Oldest qualifying sale": oldest_sale.strftime("%d %b %Y"),
            "Days since sale": age_days,
        })

    if follow_up_rows:
        follow_up_df = pd.DataFrame(follow_up_rows)
        follow_up_df = follow_up_df.sort_values(
            ["Outstanding (Rs)", "Days since sale"],
            ascending=[False, False],
        )

        high_count = int(
            (follow_up_df["Segment"] == "High").sum()
        )

        medium_count = int(
            (follow_up_df["Segment"] == "Medium").sum()
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric("🔴 High Risk", high_count)

        with col2:
            st.metric("🟠 Medium Risk", medium_count)

        st.warning(
            "These customers may need a follow-up call. "
            "Confirm their latest payment history before contacting them."
        )

        st.dataframe(
            follow_up_df,
            use_container_width=True,
            hide_index=True,
        )

        csv_data = follow_up_df.to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "Download Follow-up List (CSV)",
            data=csv_data,
            file_name=f"mk_agro_follow_up_{today.isoformat()}.csv",
            mime="text/csv",
            use_container_width=True,
        )

        with st.expander("View contact details"):
            for row in follow_up_rows:
                st.markdown(
                    f"**{row['Customer']}**  \n"
                    f"Phone: {row['Phone']}  \n"
                    f"Outstanding: {money(row['Outstanding (Rs)'])}  \n"
                    f"Segment: {row['Segment']}  \n"
                    f"Days since qualifying sale: {row['Days since sale']}"
                )
                st.divider()

    else:
        st.success(
            "No customers currently match the outstanding and age "
            "criteria for follow-up."
        )

    # -----------------------------------------------------
    # DATA SUMMARY
    # -----------------------------------------------------

    st.markdown("---")

    with st.expander("View reporting details"):
        col1, col2 = st.columns(2)

        with col1:
            st.write("**Reporting period**")
            st.write(period)

            if start_date and end_date:
                st.write(
                    f"{start_date.strftime('%d %b %Y')} – "
                    f"{end_date.strftime('%d %b %Y')}"
                )
            else:
                st.write("All available dates")

        with col2:
            st.write("**Transactions included**")
            st.write(f"Sale invoices: {sale_count}")
            st.write(f"Payment records: {payment_count}")
            st.write(f"Registered customers: {total_customers}")

        st.caption(
            "Payment totals include active payment records, including "
            "initial payments attached to sales. The outstanding KPI "
            "uses current customer balances and is not date-filtered."
        )


# =========================================================
# COMPATIBLE PAGE ENTRY POINTS
# =========================================================

def show_page():
    show_dashboard_page()


if __name__ == "__main__":
    show_dashboard_page()
