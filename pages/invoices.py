
import streamlit as st
import streamlit.components.v1 as components

from datetime import date
from io import BytesIO
from html import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from db_functions import get_all_invoices, get_invoice
from ui_functions import apply_theme, page_title, section_title


# ==================================================
# PAGE SETUP
# ==================================================

apply_theme()

page_title(
    "Invoices",
    "View, download, and print customer sale invoices and payment receipts."
)


# ==================================================
# HELPERS
# ==================================================

def money(value):
    return f"Rs {float(value or 0):,.2f}"


def safe_text(value):
    return escape(str(value or ""))


def invoice_type_label(invoice_type):
    if invoice_type == "sale":
        return "Sale Invoice"
    if invoice_type == "payment_receipt":
        return "Payment Receipt"
    return str(invoice_type or "Invoice").replace("_", " ").title()


def invoice_amounts(invoice):
    """Return the amount received and outstanding for display."""

    invoice_type = invoice.get("invoice_type", "")

    if invoice_type == "payment_receipt":
        amount_received = float(
            invoice.get("payment_given", 0) or 0
        )
        total_bill = 0.0
    else:
        amount_received = float(
            invoice.get("payment_given", 0) or 0
        )
        total_bill = float(
            invoice.get("total_bill", 0) or 0
        )

    return total_bill, amount_received


# ==================================================
# PDF GENERATION
# ==================================================

def create_invoice_pdf(invoice):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "MKAgroTitle",
        parent=styles["Title"],
        fontSize=22,
        textColor=colors.HexColor("#198754"),
        alignment=TA_CENTER,
        spaceAfter=5,
    )

    subtitle_style = ParagraphStyle(
        "MKAgroSubtitle",
        parent=styles["Normal"],
        fontSize=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#555555"),
    )

    normal_style = styles["Normal"]

    invoice_id = invoice.get("invoice_id", "")
    invoice_date = invoice.get("invoice_date", "")
    invoice_type = invoice.get("invoice_type", "")

    customer_name = invoice.get("customer_name", "")
    customer_id = invoice.get("customer_id", "")
    customer_phone = invoice.get("customer_phone", "")
    customer_email = invoice.get("customer_email", "")
    customer_address = invoice.get("customer_address", "")

    total_bill = float(invoice.get("total_bill", 0) or 0)
    payment_given = float(invoice.get("payment_given", 0) or 0)
    previous_balance = float(
        invoice.get("previous_balance", 0) or 0
    )
    net_balance = float(invoice.get("net_balance", 0) or 0)

    if invoice_type == "payment_receipt":
        heading = "PAYMENT RECEIPT"
        transaction_description = (
            invoice.get("products", "") or "Payment received"
        )
    else:
        heading = "SALE INVOICE"
        transaction_description = (
            invoice.get("products", "") or "Sale"
        )

    story = [
        Paragraph("MK AGRO COMPANY", title_style),
        Paragraph(heading, subtitle_style),
        Spacer(1, 10 * mm),
    ]

    info_data = [
        [
            "Invoice ID",
            f"INV-{invoice_id}",
            "Date",
            str(invoice_date),
        ],
        [
            "Customer ID",
            str(customer_id),
            "Customer",
            safe_text(customer_name),
        ],
    ]

    info_table = Table(
        info_data,
        colWidths=[28 * mm, 38 * mm, 22 * mm, 65 * mm],
    )

    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1),
         colors.HexColor("#E8F5E9")),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#D1D5DB")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.extend([
        info_table,
        Spacer(1, 6 * mm),
        Paragraph(
            f"<b>Phone:</b> {safe_text(customer_phone) or 'Not provided'}",
            normal_style,
        ),
        Paragraph(
            f"<b>Email:</b> {safe_text(customer_email) or 'Not provided'}",
            normal_style,
        ),
        Paragraph(
            f"<b>Address:</b> {safe_text(customer_address) or 'Not provided'}",
            normal_style,
        ),
        Spacer(1, 8 * mm),
    ])

    description = Paragraph(
        safe_text(transaction_description).replace("\n", "<br/>"),
        normal_style,
    )

    if invoice_type == "payment_receipt":
        transaction_data = [
            ["Payment Details", "Amount Received"],
            [description, money(payment_given)],
        ]
    else:
        transaction_data = [
            ["Sale Details", "Total Bill"],
            [description, money(total_bill)],
        ]

    transaction_table = Table(
        transaction_data,
        colWidths=[115 * mm, 47 * mm],
    )

    transaction_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#198754")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    story.extend([
        transaction_table,
        Spacer(1, 8 * mm),
    ])

    if invoice_type == "payment_receipt":
        summary_data = [
            ["Previous Outstanding", money(previous_balance)],
            ["Payment Received", money(payment_given)],
            ["Remaining Outstanding", money(net_balance)],
        ]
    else:
        summary_data = [
            ["Previous Outstanding", money(previous_balance)],
            ["Current Sale Bill", money(total_bill)],
            ["Payment Received With Sale", money(payment_given)],
            ["Net Outstanding", money(net_balance)],
        ]

    summary_table = Table(
        summary_data,
        colWidths=[105 * mm, 57 * mm],
        hAlign="RIGHT",
    )

    summary_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#D1D5DB")),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1),
         colors.HexColor("#E8F5E9")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.extend([
        summary_table,
        Spacer(1, 15 * mm),
        Paragraph(
            "Thank you for your business!",
            ParagraphStyle(
                "MKAgroFooter",
                parent=normal_style,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#198754"),
            ),
        ),
    ])

    document.build(story)
    buffer.seek(0)

    return buffer.getvalue()


# ==================================================
# PRINT-FRIENDLY INVOICE
# ==================================================

def show_print_invoice(invoice):
    invoice_id = safe_text(invoice.get("invoice_id"))
    invoice_date = safe_text(invoice.get("invoice_date"))
    customer_name = safe_text(invoice.get("customer_name"))
    customer_id = safe_text(invoice.get("customer_id"))
    phone = safe_text(invoice.get("customer_phone")) or "Not provided"
    address = safe_text(invoice.get("customer_address")) or "Not provided"

    invoice_type = invoice.get("invoice_type", "")
    total_bill = float(invoice.get("total_bill", 0) or 0)
    payment_given = float(invoice.get("payment_given", 0) or 0)
    previous_balance = float(
        invoice.get("previous_balance", 0) or 0
    )
    net_balance = float(invoice.get("net_balance", 0) or 0)

    details = safe_text(invoice.get("products", "")).replace(
        "\n", "<br/>"
    )

    if invoice_type == "payment_receipt":
        heading = "PAYMENT RECEIPT"
        transaction_label = "Payment Received"
        transaction_amount = payment_given
        summary_rows = f"""
            <tr><td>Previous Outstanding</td>
                <td class="amount">{money(previous_balance)}</td></tr>
            <tr><td>Payment Received</td>
                <td class="amount">{money(payment_given)}</td></tr>
            <tr class="final"><td>Remaining Outstanding</td>
                <td class="amount">{money(net_balance)}</td></tr>
        """
    else:
        heading = "SALE INVOICE"
        transaction_label = "Total Bill"
        transaction_amount = total_bill
        summary_rows = f"""
            <tr><td>Previous Outstanding</td>
                <td class="amount">{money(previous_balance)}</td></tr>
            <tr><td>Current Sale Bill</td>
                <td class="amount">{money(total_bill)}</td></tr>
            <tr><td>Payment Received With Sale</td>
                <td class="amount">{money(payment_given)}</td></tr>
            <tr class="final"><td>Net Outstanding</td>
                <td class="amount">{money(net_balance)}</td></tr>
        """

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>MK Agro Invoice INV-{invoice_id}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                color: #1f2937;
                padding: 25px;
            }}
            h1, h2 {{
                text-align: center;
                color: #198754;
            }}
            .line {{
                border-bottom: 2px solid #198754;
                margin: 15px 0;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 18px;
            }}
            th, td {{
                border: 1px solid #d1d5db;
                padding: 10px;
                text-align: left;
            }}
            th, .final {{
                background: #e8f5e9;
            }}
            .amount {{
                text-align: right;
            }}
            .print-button {{
                background: #198754;
                color: white;
                border: 0;
                padding: 12px 22px;
                border-radius: 6px;
                cursor: pointer;
            }}
            @media print {{
                .print-button {{ display: none; }}
                body {{ padding: 0; }}
            }}
        </style>
    </head>
    <body>
        <h1>MK AGRO COMPANY</h1>
        <h2>{heading}</h2>
        <div class="line"></div>

        <p><b>Invoice ID:</b> INV-{invoice_id}</p>
        <p><b>Date:</b> {invoice_date}</p>
        <p><b>Customer:</b> {customer_name} (ID: {customer_id})</p>
        <p><b>Phone:</b> {phone}</p>
        <p><b>Address:</b> {address}</p>

        <table>
            <tr><th>Transaction Details</th><th class="amount">
                {transaction_label}</th></tr>
            <tr><td>{details or 'Transaction'}</td>
                <td class="amount">{money(transaction_amount)}</td></tr>
        </table>

        <table>
            <tr><th>Summary</th><th class="amount">Amount</th></tr>
            {summary_rows}
        </table>

        <p style="text-align:center;margin-top:35px;">
            Thank you for your business!
        </p>
        <div style="text-align:center;margin-top:25px;">
            <button class="print-button" onclick="window.print()">
                Print Invoice
            </button>
        </div>
    </body>
    </html>
    """

    components.html(html, height=850, scrolling=True)


# ==================================================
# LOAD AND FILTER INVOICES
# ==================================================

section_title(
    "Invoice Records",
    "Open an invoice to see its details, download its PDF, or print it."
)

try:
    all_invoices = get_all_invoices(include_void=True) or []
except Exception as error:
    st.error(f"Could not load invoices: {error}")
    st.stop()


if not all_invoices:
    st.info("No invoices have been created yet.")
    st.stop()


with st.container(border=True):
    st.markdown("**Search and filters**")

    search_text = st.text_input(
        "Search by invoice ID or customer",
        placeholder="Enter invoice number or customer name...",
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        type_filter = st.selectbox(
            "Invoice type",
            ["All", "Sale Invoice", "Payment Receipt"],
        )

    with col2:
        status_filter = st.selectbox(
            "Status",
            ["Active", "Void", "All"],
        )

    with col3:
        date_filter = st.selectbox(
            "Date range",
            [
                "All Dates",
                "Today",
                "Last 7 Days",
                "Last 30 Days",
                "This Year",
            ],
        )


filtered_invoices = []

today = date.today()

for invoice in all_invoices:
    invoice_id = str(invoice.get("invoice_id", ""))
    customer_name = str(invoice.get("customer_name", ""))
    invoice_type = invoice.get("invoice_type", "")
    invoice_status = invoice.get("status", "active")
    invoice_date_text = str(invoice.get("invoice_date", ""))

    search_match = (
        search_text.strip().lower() in invoice_id.lower()
        or search_text.strip().lower() in customer_name.lower()
    )

    if search_text.strip() and not search_match:
        continue

    if type_filter == "Sale Invoice" and invoice_type != "sale":
        continue

    if (
        type_filter == "Payment Receipt"
        and invoice_type != "payment_receipt"
    ):
        continue

    if status_filter == "Active" and invoice_status != "active":
        continue

    if status_filter == "Void" and invoice_status != "void":
        continue

    try:
        invoice_day = date.fromisoformat(invoice_date_text[:10])
    except ValueError:
        invoice_day = None

    if date_filter == "Today":
        if invoice_day != today:
            continue

    elif date_filter == "Last 7 Days":
        if not invoice_day or not (
            0 <= (today - invoice_day).days < 7
        ):
            continue

    elif date_filter == "Last 30 Days":
        if not invoice_day or not (
            0 <= (today - invoice_day).days < 30
        ):
            continue

    elif date_filter == "This Year":
        if not invoice_day or invoice_day.year != today.year:
            continue

    filtered_invoices.append(invoice)


# Newest invoice first.
filtered_invoices.sort(
    key=lambda item: (
        str(item.get("invoice_date", "")),
        int(item.get("invoice_id", 0)),
    ),
    reverse=True,
)


# ==================================================
# SUMMARY
# ==================================================

active_invoices = [
    invoice for invoice in filtered_invoices
    if invoice.get("status", "active") == "active"
]

sale_count = sum(
    1 for invoice in active_invoices
    if invoice.get("invoice_type") == "sale"
)

receipt_count = sum(
    1 for invoice in active_invoices
    if invoice.get("invoice_type") == "payment_receipt"
)

st.markdown("### Invoice Summary")

k1, k2, k3 = st.columns(3)

k1.metric("Invoices Found", len(filtered_invoices))
k2.metric("Sale Invoices", sale_count)
k3.metric("Payment Receipts", receipt_count)

st.caption(
    "Sale invoices include payments received with a sale. "
    "Payment receipts are for payments made without a new purchase."
)

st.markdown("---")


# ==================================================
# DISPLAY INVOICE EXPANDERS
# ==================================================

if not filtered_invoices:
    st.info("No invoices match your search and filters.")
else:
    for invoice_row in filtered_invoices:
        invoice_id = invoice_row.get("invoice_id")
        customer_name = invoice_row.get("customer_name", "Unknown Customer")
        invoice_type = invoice_row.get("invoice_type", "")
        invoice_status = invoice_row.get("status", "active")
        invoice_date = invoice_row.get("invoice_date", "")

        label = (
            f"Invoice #{invoice_id} — {customer_name} "
            f"| {invoice_type_label(invoice_type)} "
            f"| {invoice_date}"
        )

        if invoice_status == "void":
            label += " | VOID"

        with st.expander(label):
            try:
                invoice = get_invoice(invoice_id)
            except Exception as error:
                st.error(f"Could not load invoice details: {error}")
                continue

            if not invoice:
                st.warning("Invoice details could not be found.")
                continue

            total_bill, payment_given = invoice_amounts(invoice)

            st.markdown(
                f"### {invoice_type_label(invoice.get('invoice_type'))}"
            )

            if invoice.get("status") == "void":
                st.error(
                    "This invoice is marked VOID. It is shown for historical "
                    "reference and should not be treated as an active transaction."
                )

            left, right = st.columns(2)

            with left:
                st.write(f"**Invoice ID:** INV-{invoice_id}")
                st.write(f"**Customer:** {invoice.get('customer_name', '')}")
                st.write(f"**Customer ID:** {invoice.get('customer_id', '')}")
                st.write(f"**Date:** {invoice.get('invoice_date', '')}")
                st.write(
                    f"**Phone:** {invoice.get('customer_phone') or 'Not provided'}"
                )

            with right:
                st.write(f"**Type:** {invoice_type_label(invoice.get('invoice_type'))}")
                st.write(f"**Status:** {invoice.get('status', 'active').title()}")
                st.write(
                    f"**Previous Outstanding:** "
                    f"{money(invoice.get('previous_balance', 0))}"
                )

                if invoice.get("invoice_type") == "sale":
                    st.write(f"**Total Bill:** {money(total_bill)}")
                    st.write(
                        f"**Payment Received With Sale:** {money(payment_given)}"
                    )
                else:
                    st.write(
                        f"**Payment Received:** {money(payment_given)}"
                    )

                st.write(
                    f"**Net Outstanding:** "
                    f"{money(invoice.get('net_balance', 0))}"
                )

            st.markdown("**Products / Transaction Details**")

            details = invoice.get("products", "") or (
                "Payment received without a new purchase"
                if invoice.get("invoice_type") == "payment_receipt"
                else "No details entered"
            )

            st.text(details)

            st.markdown("---")

            try:
                pdf_bytes = create_invoice_pdf(invoice)

                download_col, print_col = st.columns(2)

                with download_col:
                    st.download_button(
                        label="📄 Download PDF",
                        data=pdf_bytes,
                        file_name=f"MK_Agro_Invoice_{invoice_id}.pdf",
                        mime="application/pdf",
                        key=f"download_invoice_{invoice_id}",
                        use_container_width=True,
                    )

                with print_col:
                    if st.button(
                        "🖨️ Show Print Version",
                        key=f"print_invoice_{invoice_id}",
                        use_container_width=True,
                    ):
                        st.session_state[
                            "print_invoice_id"
                        ] = invoice_id

            except Exception as error:
                st.error(f"Could not generate the PDF: {error}")

            if st.session_state.get("print_invoice_id") == invoice_id:
                st.markdown("#### Print Preview")
                show_print_invoice(invoice)

                if st.button(
                    "Close Print Preview",
                    key=f"close_print_{invoice_id}",
                ):
                    del st.session_state["print_invoice_id"]
                    st.rerun()
