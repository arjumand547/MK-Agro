import streamlit as st
from datetime import date
from io import BytesIO
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from db_functions import (
    get_all_customers,
    get_customer,
    get_customer_balance,
    create_sale,
    add_payment,
    get_invoice,
)

from ui_functions import apply_theme, page_title, section_title


# =========================================================
# PAGE SETUP
# =========================================================

apply_theme()

page_title(
    "Add Sale Record",
    "Record a sale or collect a payment against an existing outstanding balance."
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def money(value):
    return f"Rs {float(value or 0):,.2f}"


def get_balance(customer_id):
    result = get_customer_balance(customer_id)

    if not result:
        return 0.0

    if isinstance(result, dict):
        return float(
            result.get("outstanding_balance", 0) or 0
        )

    return float(result or 0)


def pdf_text(value):
    return escape(str(value if value is not None else ""))


def build_pdf(title, document_number, transaction_date, customer,
              details, bill_amount, previous_balance,
              payment_amount, net_balance):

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
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "MKAgroSubtitle",
        parent=styles["Normal"],
        fontSize=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#555555"),
    )

    normal_style = styles["Normal"]
    story = []

    story.append(Paragraph("MK AGRO COMPANY", title_style))
    story.append(Paragraph(pdf_text(title), subtitle_style))
    story.append(Spacer(1, 10 * mm))

    info_table = Table(
        [
            [
                Paragraph("<b>Document No.</b>", normal_style),
                pdf_text(document_number),
                Paragraph("<b>Date</b>", normal_style),
                pdf_text(transaction_date),
            ],
            [
                Paragraph("<b>Customer ID</b>", normal_style),
                str(customer.get("customer_id", "")),
                Paragraph("<b>Customer</b>", normal_style),
                Paragraph(
                    pdf_text(customer.get("name", "")),
                    normal_style,
                ),
            ],
            [
                Paragraph("<b>Phone</b>", normal_style),
                Paragraph(
                    pdf_text(customer.get("phone", "") or "Not provided"),
                    normal_style,
                ),
                Paragraph("<b>Address</b>", normal_style),
                Paragraph(
                    pdf_text(customer.get("address", "") or "Not provided"),
                    normal_style,
                ),
            ],
        ],
        colWidths=[30 * mm, 43 * mm, 25 * mm, 64 * mm],
    )

    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1),
         colors.HexColor("#E8F5E9")),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(info_table)
    story.append(Spacer(1, 8 * mm))

    detail_text = str(details or "").replace("\r\n", "\n")
    detail_text = detail_text.replace("\r", "\n")

    detail_paragraph = Paragraph(
        "<br/>".join(
            pdf_text(line) for line in detail_text.split("\n")
        ),
        normal_style,
    )

    detail_table = Table(
        [
            ["Transaction Details", "Amount"],
            [detail_paragraph, money(bill_amount)],
        ],
        colWidths=[115 * mm, 47 * mm],
    )

    detail_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#198754")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 1), (1, 1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    story.append(detail_table)
    story.append(Spacer(1, 8 * mm))

    summary_table = Table(
        [
            ["Previous Outstanding", money(previous_balance)],
            ["Current Sale Bill", money(bill_amount)],
            ["Cash Received", money(payment_amount)],
            ["Remaining Outstanding", money(net_balance)],
        ],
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
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    story.append(summary_table)
    story.append(Spacer(1, 15 * mm))

    story.append(
        Paragraph(
            "Thank you for your business!",
            ParagraphStyle(
                "MKAgroFooter",
                parent=normal_style,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#198754"),
            ),
        )
    )

    document.build(story)
    buffer.seek(0)

    return buffer.getvalue()


# =========================================================
# LOAD CUSTOMERS
# =========================================================

customers = get_all_customers() or []

if not customers:
    st.warning(
        "No customers are registered yet. "
        "Please add a customer in the Customers module first."
    )
    st.stop()

customer_options = {
    f'{c["customer_id"]} — {c["name"]}': c["customer_id"]
    for c in customers
}


# =========================================================
# NEW TRANSACTION FORM
# =========================================================

section_title(
    "New Sale or Outstanding Payment",
    "Enter products for a new sale, or leave the products field empty "
    "to collect a payment against previous outstanding."
)

with st.form("add_sale_form"):

    selected_label = st.selectbox(
        "Select Customer *",
        options=list(customer_options.keys()),
    )

    customer_id = customer_options[selected_label]

    sale_date = st.date_input(
        "Transaction Date",
        value=date.today(),
    )

    products = st.text_area(
        "Products / Sale Details",
        placeholder=(
            "For a sale:\n"
            "DAP Fertilizer - 5 bags\n"
            "Urea Fertilizer - 3 bags\n\n"
            "For a payment against previous outstanding, "
            "leave this field empty."
        ),
        help=(
            "Leave this field empty when the customer is only "
            "paying an amount against their existing outstanding."
        ),
    )

    total_bill = st.number_input(
        "Total Bill (Rs)",
        min_value=0.0,
        value=0.0,
        step=1000.0,
        help=(
            "Enter the new sale bill. Keep it at zero when "
            "collecting a payment without a new sale."
        ),
    )

    payment_given = st.number_input(
        "Cash Received Now (Rs)",
        min_value=0.0,
        value=0.0,
        step=500.0,
        help=(
            "For a sale, payment may cover the previous outstanding "
            "plus the current bill. For a payment-only transaction, "
            "it cannot exceed the existing outstanding."
        ),
    )

    save_transaction = st.form_submit_button(
        "Save Transaction & Generate Document",
        use_container_width=True,
    )

    if save_transaction:

        try:
            # Read the latest outstanding balance at submission time.
            previous_balance = get_balance(customer_id)

            has_products = bool(products.strip())

            # -------------------------------------------------
            # CASE 1: PAYMENT AGAINST PREVIOUS OUTSTANDING
            # -------------------------------------------------

            if not has_products:

                if total_bill > 0:
                    st.error(
                        "Products are empty, but a sale bill was entered. "
                        "Set Total Bill to Rs 0 for a payment-only transaction."
                    )

                elif payment_given <= 0:
                    st.error(
                        "Enter a payment greater than zero."
                    )

                elif previous_balance <= 0:
                    st.error(
                        "This customer has no outstanding balance. "
                        "A payment against previous outstanding cannot be recorded."
                    )

                elif payment_given > previous_balance:
                    st.error(
                        "Payment exceeds the customer's existing outstanding. "
                        f"Maximum allowed payment: {money(previous_balance)}."
                    )

                else:
                    result = add_payment(
                        customer_id=customer_id,
                        amount=payment_given,
                        payment_date=sale_date.isoformat(),
                        notes="Payment received against previous outstanding balance.",
                    )

                    # Keep receipt information for display after rerun.
                    st.session_state["last_transaction"] = {
                        "type": "payment",
                        "customer_id": customer_id,
                        "payment_id": result.get("payment_id"),
                        "invoice_id": result.get("receipt_invoice_id"),
                        "date": sale_date.isoformat(),
                        "amount": float(payment_given),
                        "previous_balance": previous_balance,
                        "net_balance": get_balance(customer_id),
                    }

                    st.session_state.pop(
                        "last_created_sale_invoice_id", None
                    )
                    st.session_state.pop(
                        "last_created_sale_customer_id", None
                    )

                    st.success(
                        "Payment recorded successfully. "
                        "A payment receipt has been generated."
                    )

                    st.rerun()

            # -------------------------------------------------
            # CASE 2: NEW SALE
            # -------------------------------------------------

            else:

                if total_bill <= 0:
                    st.error(
                        "The total bill must be greater than zero "
                        "when products or sale details are entered."
                    )

                else:
                    # A sale may receive more than the current bill,
                    # but cannot receive more than the full amount owed.
                    maximum_payment = previous_balance + total_bill

                    if payment_given > maximum_payment:
                        st.error(
                            "Cash received exceeds the customer's total "
                            "outstanding after adding this sale. "
                            f"Maximum allowed payment: "
                            f"{money(maximum_payment)} "
                            f"(previous outstanding {money(previous_balance)} "
                            f"+ current bill {money(total_bill)})."
                        )

                    else:
                        result = create_sale(
                            customer_id=customer_id,
                            products=products.strip(),
                            total_bill=total_bill,
                            payment_given=payment_given,
                            invoice_date=sale_date.isoformat(),
                        )

                        st.session_state["last_transaction"] = {
                            "type": "sale",
                            "customer_id": customer_id,
                            "invoice_id": result["invoice_id"],
                            "date": sale_date.isoformat(),
                            "amount": float(payment_given),
                            "bill": float(total_bill),
                            "previous_balance": previous_balance,
                            "net_balance": get_balance(customer_id),
                        }

                        st.session_state[
                            "last_created_sale_invoice_id"
                        ] = result["invoice_id"]

                        st.session_state[
                            "last_created_sale_customer_id"
                        ] = customer_id

                        st.success(
                            f'Sale saved successfully. '
                            f'Invoice INV-{result["invoice_id"]} generated.'
                        )

                        st.rerun()

        except Exception as error:
            st.error(
                f"Could not save the transaction: {error}"
            )


# =========================================================
# CUSTOMER BALANCE PREVIEW
# =========================================================

section_title(
    "Customer Balance",
    "Review the customer's current balance and maximum permitted payment."
)

preview_label = st.selectbox(
    "Customer for balance preview",
    options=list(customer_options.keys()),
    key="sale_balance_preview_customer",
)

preview_customer_id = customer_options[preview_label]

try:
    previous_balance = get_balance(preview_customer_id)

    st.metric(
        "Previous Outstanding",
        money(previous_balance),
    )

    st.caption(
        "For a payment without a new sale, the maximum payment is "
        "the previous outstanding balance. For a new sale, the maximum "
        "payment is the previous outstanding plus the current sale bill."
    )

except Exception as error:
    st.warning(
        f"Could not load the customer balance: {error}"
    )


# =========================================================
# LAST GENERATED SALE INVOICE OR PAYMENT RECEIPT
# =========================================================

transaction = st.session_state.get("last_transaction")

if transaction:

    st.markdown("---")

    if transaction["type"] == "sale":

        section_title(
            "Generated Sale Invoice",
            "Download the sale invoice as a PDF."
        )

        try:
            invoice_id = transaction["invoice_id"]
            customer_id = transaction["customer_id"]

            invoice = get_invoice(invoice_id)
            customer = get_customer(customer_id)

            if invoice and customer:

                if invoice.get("invoice_type") != "sale":
                    st.error(
                        "The selected record is not a sale invoice."
                    )
                else:
                    bill = float(
                        invoice.get("total_bill", 0) or 0
                    )

                    cash = float(
                        invoice.get("payment_given", 0) or 0
                    )

                    previous = float(
                        invoice.get(
                            "previous_balance",
                            transaction["previous_balance"],
                        ) or 0
                    )

                    net = float(
                        invoice.get(
                            "net_balance",
                            transaction["net_balance"],
                        ) or 0
                    )

                    st.success(
                        f"Invoice INV-{invoice_id} is ready."
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Sale Bill",
                        money(bill),
                    )

                    col2.metric(
                        "Cash Received",
                        money(cash),
                    )

                    col3.metric(
                        "Net Outstanding",
                        money(net),
                    )

                    pdf_bytes = build_pdf(
                        title="SALE INVOICE",
                        document_number=f"INV-{invoice_id}",
                        transaction_date=invoice.get(
                            "invoice_date",
                            transaction["date"],
                        ),
                        customer=customer,
                        details=invoice.get(
                            "products",
                            "Sale",
                        ) or "Sale",
                        bill_amount=bill,
                        previous_balance=previous,
                        payment_amount=cash,
                        net_balance=net,
                    )

                    st.download_button(
                        label="📄 Download Sale Invoice (PDF)",
                        data=pdf_bytes,
                        file_name=(
                            f"MK_Agro_Sale_Invoice_{invoice_id}.pdf"
                        ),
                        mime="application/pdf",
                        use_container_width=True,
                        key=f"download_sale_invoice_{invoice_id}",
                    )

            else:
                st.warning(
                    "The sale was saved, but invoice or customer "
                    "details could not be loaded."
                )

        except Exception as error:
            st.error(
                f"Could not generate the sale invoice: {error}"
            )

    elif transaction["type"] == "payment":

        section_title(
            "Generated Payment Receipt",
            "Download the receipt for payment against previous outstanding."
        )

        try:
            customer = get_customer(
                transaction["customer_id"]
            )

            payment_id = transaction.get("payment_id")
            invoice_id = transaction.get("invoice_id")
            amount = float(transaction["amount"])
            previous = float(transaction["previous_balance"])
            net = float(transaction["net_balance"])

            st.success(
                "Payment recorded successfully."
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Previous Outstanding",
                money(previous),
            )

            col2.metric(
                "Payment Received",
                money(amount),
            )

            col3.metric(
                "Remaining Outstanding",
                money(net),
            )

            if customer:

                receipt_number = (
                    f"INV-{invoice_id}"
                    if invoice_id is not None
                    else f"PAY-{payment_id}"
                )

                pdf_bytes = build_pdf(
                    title="PAYMENT RECEIPT",
                    document_number=receipt_number,
                    transaction_date=transaction["date"],
                    customer=customer,
                    details=(
                        "Payment received against previous "
                        "outstanding balance. No new sale was recorded."
                    ),
                    bill_amount=0,
                    previous_balance=previous,
                    payment_amount=amount,
                    net_balance=net,
                )

                st.download_button(
                    label="📄 Download Payment Receipt (PDF)",
                    data=pdf_bytes,
                    file_name=(
                        f"MK_Agro_Payment_Receipt_{payment_id}.pdf"
                    ),
                    mime="application/pdf",
                    use_container_width=True,
                    key=f"download_payment_receipt_{payment_id}",
                )

            else:
                st.warning(
                    "The payment was saved, but customer details "
                    "could not be loaded."
                )

        except Exception as error:
            st.error(
                f"Could not generate the payment receipt: {error}"
            )
