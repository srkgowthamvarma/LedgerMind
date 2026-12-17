import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="LedgerMind",
    page_icon="🧾",
    layout="wide"
)

st.title("🧾 LedgerMind")
st.subheader("AI-powered Accounts Payable Exception Review")
st.caption(
    "An AI finance assistant that remembers previous cases "
    "and learns from human decisions."
)

st.divider()

# --------------------------------
# STEP 1: UPLOAD PDF
# --------------------------------

st.header("1. Upload your invoice")

with st.form("upload_form"):
    uploaded_file = st.file_uploader(
        "Choose an invoice PDF",
        type=["pdf"]
    )

    extract_button = st.form_submit_button(
        "Extract invoice details",
        type="primary"
    )

if extract_button:

    if uploaded_file is None:
        st.error("Please upload a PDF first.")

    else:
        try:
            with st.spinner("Reading your invoice..."):

                response = requests.post(
                    f"{API_URL}/upload-invoice",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "application/pdf"
                        )
                    },
                    timeout=60
                )

                response.raise_for_status()
                extracted = response.json()

                # Store extracted information
                st.session_state["verified_vendor"] = (
                    extracted.get("vendor") or ""
                )

                st.session_state["verified_invoice_number"] = (
                    extracted.get("invoice_number") or ""
                )

                st.session_state["verified_invoice_amount"] = float(
                    extracted.get("invoice_amount") or 0
                )

                st.session_state["verified_po_number"] = (
                    extracted.get("purchase_order_number") or ""
                )

                # Clear previous analysis when a new invoice is uploaded
                st.session_state.pop("invoice_result", None)
                st.session_state.pop("invoice_data", None)
                st.session_state.pop("review_saved", None)

                st.success("Invoice extracted successfully!")

        except requests.RequestException as error:
            st.error(f"Could not extract invoice: {error}")

# --------------------------------
# STEP 2: VERIFY EXTRACTED DETAILS
# --------------------------------

if "verified_vendor" in st.session_state:

    st.divider()
    st.header("2. Verify invoice information")

    st.info(
        "Please verify the extracted information before analysis. "
        "You are responsible for confirming that the details are correct."
    )

    st.text_input(
        "Vendor name",
        key="verified_vendor"
    )

    st.text_input(
        "Invoice number",
        key="verified_invoice_number"
    )

    st.number_input(
        "Invoice amount (₹)",
        min_value=0.0,
        step=500.0,
        key="verified_invoice_amount"
    )

    st.text_input(
        "Purchase order number",
        key="verified_po_number"
    )

    # PO amount is currently entered manually
    if "verified_po_amount" not in st.session_state:
        st.session_state["verified_po_amount"] = 55000.0

    st.number_input(
        "Purchase order amount (₹)",
        min_value=0.0,
        step=500.0,
        key="verified_po_amount"
    )

    # --------------------------------
    # STEP 3: ANALYZE WITH HINDSIGHT
    # --------------------------------

    if st.button(
        "Analyze invoice with memory",
        type="primary",
        use_container_width=True
    ):

        invoice_data = {
            "vendor": st.session_state["verified_vendor"],
            "invoice_number": st.session_state["verified_invoice_number"],
            "invoice_amount": st.session_state["verified_invoice_amount"],
            "purchase_order_amount": st.session_state["verified_po_amount"]
        }

        if not invoice_data["vendor"].strip():
            st.error("Please enter the vendor name.")

        elif not invoice_data["invoice_number"].strip():
            st.error("Please enter the invoice number.")

        elif invoice_data["invoice_amount"] <= 0:
            st.error("Please enter a valid invoice amount.")

        elif invoice_data["purchase_order_amount"] <= 0:
            st.error("Please enter a valid purchase order amount.")

        else:
            try:
                with st.spinner(
                    "Checking invoice and recalling previous cases..."
                ):

                    response = requests.post(
                        f"{API_URL}/check-invoice-with-memory",
                        json=invoice_data,
                        timeout=60
                    )

                    response.raise_for_status()

                    st.session_state["invoice_result"] = response.json()
                    st.session_state["invoice_data"] = invoice_data

                    st.session_state.pop("review_saved", None)

            except requests.RequestException as error:
                st.error(f"Analysis failed: {error}")

# --------------------------------
# STEP 4: DISPLAY ANALYSIS
# --------------------------------

if "invoice_result" in st.session_state:

    result = st.session_state["invoice_result"]
    invoice_data = st.session_state["invoice_data"]

    st.divider()
    st.header("3. LedgerMind analysis")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Invoice amount",
        f"₹{result['invoice_amount']:,.2f}"
    )

    col2.metric(
        "Purchase order",
        f"₹{result['purchase_order_amount']:,.2f}"
    )

    col3.metric(
        "Amount difference",
        f"₹{result['difference']:,.2f}"
    )

    st.write("**Invoice status:**", result["status"])

    if result["recommendation"] == (
        "FLAG_SIMILAR_PREVIOUSLY_REJECTED_CASE"
    ):
        st.warning(
            "⚠️ Similar to a previously rejected invoice!"
        )

    elif result["status"] == "REVIEW_REQUIRED":
        st.warning(
            "⚠️ Invoice amount mismatch requires human review."
        )

    else:
        st.success("No amount mismatch detected.")

    st.subheader("LedgerMind recommendation")

    st.info(result["recommendation"])

    st.write(result["explanation"])

    # --------------------------------
    # STEP 5: SHOW PREVIOUS MEMORIES
    # --------------------------------

    st.divider()
    st.header("4. What LedgerMind remembers")

    previous_cases = result.get("previous_cases", [])

    if previous_cases:

        for index, memory in enumerate(previous_cases, start=1):

            with st.expander(f"Previous memory {index}"):

                st.write(memory)

    else:
        st.write(
            "No previous cases were found for this vendor."
        )

    # --------------------------------
    # STEP 6: HUMAN REVIEW
    # --------------------------------

    st.divider()
    st.header("5. Human review")

    st.write(
        "LedgerMind recommends. A human reviewer makes "
        "the final decision."
    )

    if st.session_state.get("review_saved"):

        st.success(
            "Human decision successfully saved to Hindsight memory!"
        )

    else:

        with st.form("review_form"):

            decision = st.selectbox(
                "Your decision",
                [
                    "APPROVED",
                    "REJECTED",
                    "NEEDS_MORE_INFO"
                ]
            )

            reason = st.text_area(
                "Explain your decision",
                placeholder=(
                    "Example: The extra delivery charge "
                    "was not authorized."
                )
            )

            submit_review = st.form_submit_button(
                "Submit human decision",
                type="primary",
                use_container_width=True
            )

        if submit_review:

            if not reason.strip():

                st.error(
                    "Please explain the reason for your decision."
                )

            else:

                review_data = {
                    "vendor": invoice_data["vendor"],
                    "invoice_number": invoice_data["invoice_number"],
                    "invoice_amount": invoice_data["invoice_amount"],
                    "purchase_order_amount": (
                        invoice_data["purchase_order_amount"]
                    ),
                    "decision": decision,
                    "reason": reason
                }

                try:

                    with st.spinner(
                        "Saving human decision to Hindsight..."
                    ):

                        response = requests.post(
                            f"{API_URL}/review-invoice",
                            json=review_data,
                            timeout=60
                        )

                        response.raise_for_status()

                        st.session_state["review_saved"] = True

                    st.success(
                        "Decision saved successfully to Hindsight!"
                    )

                    st.json(response.json())

                except requests.RequestException as error:

                    st.error(
                        f"Could not save the decision: {error}"
                    )

# --------------------------------
# FOOTER
# --------------------------------

st.divider()

st.caption(
    "LedgerMind | Human-supervised AI for smarter invoice exception handling"
)