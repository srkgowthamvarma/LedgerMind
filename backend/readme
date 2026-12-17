# LedgerMind 🧾
### A Human-Supervised, Memory-Powered Accounts Payable Exception Agent

**LedgerMind helps finance teams identify suspicious invoice discrepancies by remembering previous cases and using human-reviewed decisions as context for future recommendations.**

Traditional invoice checking often treats every invoice as a new problem. LedgerMind introduces a memory layer: it recalls relevant historical cases, explains why an invoice deserves attention, and lets a human reviewer make the final decision.

## 💡 The Problem

Finance teams process invoices from multiple vendors. Repeated unauthorized charges, invoice mismatches, and recurring exceptions can be difficult to identify when previous decisions are scattered across records.

## 🚀 Our Solution

LedgerMind combines invoice extraction, purchase-order comparison, Hindsight long-term memory, and human oversight.

### How it works

1. **Upload:** A reviewer uploads an invoice PDF.
2. **Extract:** Python extracts invoice details from selectable PDF text.
3. **Verify:** A human checks and corrects extracted information.
4. **Analyze:** LedgerMind compares invoice and purchase-order amounts.
5. **Recall:** Hindsight retrieves relevant historical decisions.
6. **Recommend:** LedgerMind flags cases that resemble previously rejected exceptions.
7. **Review:** A human approves, rejects, or requests more information.
8. **Remember:** The human decision and reason are explicitly retained in Hindsight.

## 🧠 Why Hindsight?

Hindsight is central to LedgerMind's workflow. It provides persistent memory across invoice-review interactions.

For example:

- Invoice INV-005 from ABC Enterprises contained a ₹5,000 discrepancy.
- A human reviewer rejected it because the additional delivery charge was unauthorized.
- That decision was retained in Hindsight.
- When a later invoice from the same vendor contains a similar exception, LedgerMind can recall the earlier case and flag it for review.

**The system does not automatically approve or pay invoices. Human reviewers remain responsible for final decisions.**

## 🏗️ Architecture

```text
             Invoice PDF
                  |
                  v
          PDF Text Extraction
                  |
                  v
          Human Verification
                  |
                  v
        Invoice / PO Comparison
                  |
                  v
          Hindsight Recall
                  |
                  v
       Memory-Assisted Analysis
                  |
                  v
        Human Review Decision
                  |
                  v
          Hindsight Retain
                  |
                  +------> Future Invoice Reviews
```

## 🛠️ Technology Stack

- Python
- FastAPI
- Streamlit
- Hindsight (`hindsight-client`)
- Pydantic
- PyPDF
- Requests

## ▶️ Run Locally

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd LedgerMind/backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file inside `backend`:

```env
HINDSIGHT_API_KEY=your_api_key
HINDSIGHT_BASE_URL=your_hindsight_api_endpoint
```

Never commit your `.env` file or expose API credentials.

### 5. Start the backend

```bash
uvicorn main:app --reload
```

### 6. Start the dashboard in a second terminal

```bash
streamlit run dashboard.py
```

## 🔒 Human Oversight and Safety

- Extracted invoice details must be verified by a human.
- Historical memory supports recommendations, not automatic financial decisions.
- No invoice is automatically approved or paid.
- API credentials must remain private.

## ⚠️ Current Limitations

- PDF extraction currently supports selectable text and the invoice formats covered by the extraction rules.
- Scanned PDFs require OCR, which is not yet implemented.
- Purchase-order amounts are currently entered manually.
- Memory-assisted recommendations currently use a simple rule-based keyword check rather than a fully developed LLM reasoning pipeline.

## 🌍 Real-World Impact

LedgerMind aims to help accounts-payable teams identify recurring invoice exceptions, preserve institutional knowledge, and make more consistent review decisions.

**Remember the decision. Improve the next review. Keep humans in control.**

## 📌 Project Status

Hackathon prototype — under active development.

Built using Hindsight for persistent memory and human-supervised invoice review.