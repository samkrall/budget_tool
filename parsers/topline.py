import hashlib
import pandas as pd
from categories import auto_categorize


def parse(file) -> list[dict]:
    """Parse a Topline Credit Union CSV export into a list of transaction dicts.

    Attempts to auto-detect columns. Expected columns typically include:
    Date, Description, Amount (or Debit/Credit split).
    """
    df = pd.read_csv(file)
    df.columns = df.columns.str.strip()

    # Try to identify the right columns by common names
    date_col = _find_column(df, ["Date", "Transaction Date", "Posting Date", "Posted Date"])
    desc_col = _find_column(df, ["Description", "Memo", "Narrative", "Details"])
    amount_col = _find_column(df, ["Amount", "Transaction Amount"])
    debit_col = _find_column(df, ["Debit", "Withdrawal"])
    credit_col = _find_column(df, ["Credit", "Deposit"])

    if date_col is None or desc_col is None:
        raise ValueError(
            f"Could not identify required columns. Found: {list(df.columns)}. "
            "Need at least a Date and Description column."
        )

    rows = []
    for _, r in df.iterrows():
        date = str(r[date_col]).strip()
        description = str(r[desc_col]).strip()

        if amount_col:
            amount = float(r[amount_col])
        elif debit_col and credit_col:
            debit = _to_float(r.get(debit_col))
            credit = _to_float(r.get(credit_col))
            amount = credit - debit
        else:
            raise ValueError("Could not determine amount column(s).")

        hash_input = f"topline|{date}|{description}|{amount}"
        txn_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        rows.append({
            "date": pd.to_datetime(date).strftime("%Y-%m-%d"),
            "description": description,
            "amount": amount,
            "category": auto_categorize(description),
            "account": "Topline CU",
            "original_description": description,
            "transaction_hash": txn_hash,
        })

    return rows


def _find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Find the first matching column name (case-insensitive)."""
    col_lower = {c.lower(): c for c in df.columns}
    for name in candidates:
        if name.lower() in col_lower:
            return col_lower[name.lower()]
    return None


def _to_float(val) -> float:
    if pd.isna(val) or val == "":
        return 0.0
    return abs(float(str(val).replace(",", "").replace("$", "")))
