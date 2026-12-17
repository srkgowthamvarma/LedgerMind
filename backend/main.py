
import os
import re
from io import BytesIO
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from pypdf import PdfReader
from hindsight_client import Hindsight


# ==================================================
# 1. CONFIGURATION AND CONNECTION
# ==================================================

load_dotenv()

app = FastAPI(
    title="LedgerMind API",
    description="Human-supervised AI invoice exception review system"
)

api_key = os.getenv("HINDSIGHT_API_KEY")
base_url = os.getenv("HINDSIGHT_BASE_URL")

if not api_key or not base_url:
    raise ValueError(
        "Hindsight credentials are missing. Check your backend/.env file."
    )

client = Hindsight(
    base_url=base_url,
    api_key=api_key
)

BANK_ID = "ledgermind-finance"


# ==================================================
# 2. DATA MODELS
# ==================================================

class Invoice(BaseModel):
    vendor: str
    invoice_number: str
    invoice_amount: float
    purchase_order_amount: float


class ReviewDecision(BaseModel):
    vendor: str
    invoice_number: str
    invoice_amount: float
    purchase_order_amount: float
    decision: Literal[
        "APPROVED",
        "REJECTED",
        "NEEDS_MORE_INFO"
    ]
    reason: str


# ==================================================
# 3. HOME
# ==================================================

@app.get("/")
def home():
    return {
        "message": "LedgerMind is running!",
        "status": "ONLINE"
    }


# ==================================================
# 4. BASIC INVOICE CHECK
# ==================================================

@app.post("/check-invoice")
def check_invoice(invoice: Invoice):

    difference = (
        invoice.invoice_amount - invoice.purchase_order_amount
    )

    if difference > 0:
        status = "REVIEW_REQUIRED"
    elif difference < 0:
        status = "AMOUNT_BELOW_PURCHASE_ORDER"
    else:
        status = "MATCHED"

    return {
        "vendor": invoice.vendor,
        "invoice_number": invoice.invoice_number,
        "invoice_amount": invoice.invoice_amount,
        "purchase_order_amount": invoice.purchase_order_amount,
        "difference": difference,
        "status": status
    }


# ==================================================
# 5. MEMORY-BASED INVOICE ANALYSIS
# ==================================================

@app.post("/check-invoice-with-memory")
def check_invoice_with_memory(invoice: Invoice):

    # Calculate the difference
    difference = (
        invoice.invoice_amount - invoice.purchase_order_amount
    )

    if difference > 0:
        status = "REVIEW_REQUIRED"
    elif difference < 0:
        status = "AMOUNT_BELOW_PURCHASE_ORDER"
    else:
        status = "MATCHED"

    # Retrieve relevant memories
    memory_result = client.recall(
        bank_id=BANK_ID,
        query=(
            f"Previous invoice exceptions, unauthorized charges, "
            f"and human decisions involving {invoice.vendor}"
        )
    )

    previous_cases = [
        memory.text for memory in memory_result.results
    ]

    # Identify similar historical rejections
    similar_rejection_found = any(
        "reject" in memory.lower()
        and "unauthorized" in memory.lower()
        for memory in previous_cases
    )

    # Generate recommendation
    if difference > 0 and similar_rejection_found:

        recommendation = "FLAG_SIMILAR_PREVIOUSLY_REJECTED_CASE"

        explanation = (
            "A previous invoice from this vendor involved an "
            "unauthorized charge that was rejected by a human reviewer. "
            "The current invoice also has an amount difference. "
            "Compare the supporting documents before approving."
        )

    elif difference > 0:

        recommendation = "REVIEW_AMOUNT_DIFFERENCE"

        explanation = (
            "The invoice amount exceeds the purchase order amount. "
            "Review the supporting documents."
        )

    elif difference < 0:

        recommendation = "CHECK_AMOUNT_BELOW_PURCHASE_ORDER"

        explanation = (
            "The invoice amount is lower than the purchase order amount. "
            "Check whether the difference is expected."
        )

    else:

        recommendation = "NO_AMOUNT_MISMATCH_DETECTED"

        explanation = (
            "The invoice amount matches the purchase order amount. "
            "Continue with the normal verification process."
        )

    return {
        "vendor": invoice.vendor,
        "invoice_number": invoice.invoice_number,
        "invoice_amount": invoice.invoice_amount,
        "purchase_order_amount": invoice.purchase_order_amount,
        "difference": difference,
        "status": status,
        "recommendation": recommendation,
        "explanation": explanation,
        "previous_cases": previous_cases,
        "human_approval_required": True
    }


# ==================================================
# 6. HUMAN REVIEW AND MEMORY LEARNING
# ==================================================

@app.post("/review-invoice")
def review_invoice(review: ReviewDecision):

    if not review.reason.strip():
        raise HTTPException(
            status_code=400,
            detail="Please provide a reason for the decision."
        )

    # Prepare the human decision as a memory
    memory_content = (
        f"Vendor: {review.vendor}. "
        f"Invoice: {review.invoice_number}. "
        f"Invoice amount: INR {review.invoice_amount}. "
        f"Purchase order amount: INR {review.purchase_order_amount}. "
        f"Human decision: {review.decision}. "
        f"Reason: {review.reason}."
    )

    # Retain the decision in Hindsight
    client.retain(
        bank_id=BANK_ID,
        content=memory_content,
        context="Human-reviewed invoice decision"
    )

    return {
        "message": "Human decision saved successfully!",
        "vendor": review.vendor,
        "invoice_number": review.invoice_number,
        "decision": review.decision,
        "memory_saved": True
    }


# ==================================================
# 7. PDF TEXT EXTRACTION HELPER
# ==================================================

def find_field(patterns, text):
    """
    Try multiple regular expressions to find
    a field inside the extracted invoice text.
    """

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE | re.MULTILINE
        )

        if match:
            return match.group(1).strip()

    return None


# ==================================================
# 8. PDF INVOICE UPLOAD
# ==================================================

@app.post("/upload-invoice")
async def upload_invoice(file: UploadFile = File(...)):

    # Check file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF invoice."
        )

    # Read uploaded file
    pdf_bytes = await file.read()

    if not pdf_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF is empty."
        )

    # Protect the endpoint from excessively large uploads
    if len(pdf_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="PDF is too large. Maximum size is 10 MB."
        )

    # Extract text from PDF
    try:

        reader = PdfReader(BytesIO(pdf_bytes))

        if reader.is_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Password-protected PDFs are not supported."
            )

        if len(reader.pages) > 30:
            raise HTTPException(
                status_code=400,
                detail="Please upload a PDF with 30 pages or fewer."
            )

        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read this PDF. Please check the document."
        )

    if not extracted_text.strip():

        raise HTTPException(
            status_code=422,
            detail=(
                "No selectable text was found. "
                "This may be a scanned PDF. OCR support is not "
                "implemented yet."
            )
        )

    # Extract vendor name
    vendor = find_field(
        [
            r"Vendor\s*[:\-]\s*(.+)",
            r"Supplier\s*[:\-]\s*(.+)",
            r"Seller\s*[:\-]\s*(.+)"
        ],
        extracted_text
    )

    # Extract invoice number
    invoice_number = find_field(
        [
            r"Invoice\s*(?:Number|No\.?|#)\s*[:\-]\s*([A-Z0-9\-/]+)"
        ],
        extracted_text
    )

    # Extract invoice total
    invoice_amount = find_field(
        [
            r"(?:Grand\s+Total|Total\s+Amount|Invoice\s+Total|Total)"
            r"\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*"
            r"([\d,]+(?:\.\d{1,2})?)"
        ],
        extracted_text
    )

    # Extract purchase order number
    purchase_order_number = find_field(
        [
            r"PO\s*(?:Number|No\.?|#)\s*[:\-]\s*([A-Z0-9\-/]+)",
            r"Purchase\s+Order\s*(?:Number|No\.?|#)?"
            r"\s*[:\-]\s*([A-Z0-9\-/]+)"
        ],
        extracted_text
    )

    # Convert extracted amount into a number
    amount_value = None

    if invoice_amount:

        try:
            amount_value = float(
                invoice_amount.replace(",", "")
            )

        except ValueError:
            amount_value = None

    # Return extracted information for human verification
    return {
        "filename": file.filename,
        "message": "PDF text extracted successfully.",
        "vendor": vendor,
        "invoice_number": invoice_number,
        "invoice_amount": amount_value,
        "purchase_order_number": purchase_order_number,
        "purchase_order_amount": None,
        "needs_human_verification": True,
        "extracted_text": extracted_text[:10000]
    }
