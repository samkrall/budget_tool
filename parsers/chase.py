import hashlib
import pandas as pd
from categories import auto_categorize


def parse(file) -> list[dict]:
    """Parse a Chase CSV export file into a list of transaction dicts."""
    df = pd.read_csv(file)

    # Chase CSVs typically have these columns:
    # Transaction Date, Post Date, Description, Category, Type, Amount
    # Normalize column names
    df.columns = df.columns.str.strip()

    rows = []
    for _, r in df.iterrows():
        date = str(r.get("Transaction Date", r.get("Posting Date", ""))).strip()
        description = str(r.get("Description", "")).strip()
        amount = float(r.get("Amount", 0))

        # Build a hash from date + description + amount to detect duplicates
        hash_input = f"chase|{date}|{description}|{amount}"
        txn_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        rows.append({
            "date": pd.to_datetime(date).strftime("%Y-%m-%d"),
            "description": description,
            "amount": amount,
            "category": auto_categorize(description),
            "account": "Chase",
            "original_description": description,
            "transaction_hash": txn_hash,
        })

    return rows
