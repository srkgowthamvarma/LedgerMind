import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

api_key = os.getenv("HINDSIGHT_API_KEY")
base_url = os.getenv("HINDSIGHT_BASE_URL")

if not api_key or not base_url:
    raise ValueError("Hindsight credentials missing in .env")

client = Hindsight(
    base_url=base_url,
    api_key=api_key
)

BANK_ID = "ledgermind-finance"

try:
    bank = client.create_bank(
        bank_id=BANK_ID,
        name="LedgerMind Finance Memory",
        background="Remember invoice exceptions and human decisions."
    )

    print("Memory bank created:", bank.bank_id)

    client.retain(
        bank_id=BANK_ID,
        content=(
            "ABC Enterprises submitted invoice INV-001 for INR 50000 "
            "against a purchase order of INR 45000. The INR 5000 "
            "difference was an unauthorized delivery charge. "
            "A finance reviewer rejected the extra charge."
        ),
        context="Human-reviewed invoice exception"
    )

    print("First invoice memory saved!")

    result = client.recall(
        bank_id=BANK_ID,
        query="What decisions did the finance reviewer make about ABC Enterprises invoices?"
    )

    print("\nRecalled memories:")
    for memory in result.results:
        print("-", memory.text)

except Exception as error:
    print("Hindsight error:", error)

finally:
    client.close()