import sqlite3
import os
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "budget.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            date DATE NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT,
            account TEXT NOT NULL,
            original_description TEXT,
            transaction_hash TEXT UNIQUE
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS budget_targets (
            category TEXT PRIMARY KEY,
            monthly_amount REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS imports (
            id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL,
            account TEXT NOT NULL,
            count INTEGER NOT NULL
        )
    """)
    # Migrate existing transactions table if import_batch_id column is missing
    try:
        conn.execute("ALTER TABLE transactions ADD COLUMN import_batch_id TEXT")
    except Exception:
        pass
    conn.commit()
    conn.close()


def insert_transactions(rows: list[dict], batch_id: str) -> tuple[int, int]:
    """Insert transactions, skipping duplicates. Returns (inserted, skipped)."""
    conn = get_connection()
    cur = conn.cursor()
    inserted = 0
    skipped = 0
    for row in rows:
        try:
            cur.execute(
                """INSERT INTO transactions
                   (date, description, amount, category, account, original_description, transaction_hash, import_batch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    row["date"],
                    row["description"],
                    row["amount"],
                    row.get("category"),
                    row["account"],
                    row.get("original_description", row["description"]),
                    row["transaction_hash"],
                    batch_id,
                ),
            )
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1
    if inserted > 0:
        account = rows[0]["account"] if rows else "Unknown"
        cur.execute(
            "INSERT INTO imports (id, timestamp, account, count) VALUES (?, datetime('now', 'localtime'), ?, ?)",
            (batch_id, account, inserted),
        )
    conn.commit()
    conn.close()
    return inserted, skipped


def get_recent_imports() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT id, timestamp, account, count FROM imports ORDER BY timestamp DESC LIMIT 10",
        conn,
    )
    conn.close()
    return df


def delete_import(batch_id: str):
    conn = get_connection()
    conn.execute("DELETE FROM transactions WHERE import_batch_id = ?", (batch_id,))
    conn.execute("DELETE FROM imports WHERE id = ?", (batch_id,))
    conn.commit()
    conn.close()


def get_transactions(month: str | None = None, search: str | None = None, category: str | None = None, account: str | None = None) -> pd.DataFrame:
    """Fetch transactions, optionally filtered by month (YYYY-MM), search term, category, and account."""
    conn = get_connection()
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []
    if month:
        query += " AND strftime('%Y-%m', date) = ?"
        params.append(month)
    if search:
        query += " AND description LIKE ?"
        params.append(f"%{search}%")
    if category:
        if category == "Uncategorized":
            query += " AND category IS NULL"
        else:
            query += " AND category = ?"
            params.append(category)
    if account:
        query += " AND account = ?"
        params.append(account)
    query += " ORDER BY date DESC, id DESC"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def update_category(transaction_id: int, category: str):
    conn = get_connection()
    conn.execute("UPDATE transactions SET category = ? WHERE id = ?", (category, transaction_id))
    conn.commit()
    conn.close()


def bulk_update_category(transaction_ids: list[int], category: str):
    conn = get_connection()
    placeholders = ",".join("?" for _ in transaction_ids)
    conn.execute(
        f"UPDATE transactions SET category = ? WHERE id IN ({placeholders})",
        [category] + transaction_ids,
    )
    conn.commit()
    conn.close()


def delete_transactions(transaction_ids: list[int]):
    conn = get_connection()
    placeholders = ",".join("?" for _ in transaction_ids)
    conn.execute(f"DELETE FROM transactions WHERE id IN ({placeholders})", transaction_ids)
    conn.commit()
    conn.close()


def get_monthly_summary(month: str) -> pd.DataFrame:
    """Get spending by category for a given month (YYYY-MM)."""
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT category, SUM(amount) as total, COUNT(*) as count
           FROM transactions
           WHERE strftime('%Y-%m', date) = ?
           GROUP BY category
           ORDER BY total ASC""",
        conn,
        params=[month],
    )
    conn.close()
    return df


def get_available_months() -> list[str]:
    conn = get_connection()
    cur = conn.execute(
        "SELECT DISTINCT strftime('%Y-%m', date) as month FROM transactions ORDER BY month DESC"
    )
    months = [row[0] for row in cur.fetchall()]
    conn.close()
    return months


def get_monthly_comparison() -> pd.DataFrame:
    """Get spending by category by month for comparison."""
    conn = get_connection()
    df = pd.read_sql_query(
        """SELECT strftime('%Y-%m', date) as month, category, SUM(amount) as total
           FROM transactions
           GROUP BY month, category
           ORDER BY month DESC""",
        conn,
    )
    conn.close()
    return df


def get_budget_targets() -> dict:
    """Return {category: monthly_amount} dict."""
    conn = get_connection()
    cur = conn.execute("SELECT category, monthly_amount FROM budget_targets")
    targets = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return targets


def set_budget_target(category: str, amount: float):
    conn = get_connection()
    conn.execute(
        "INSERT INTO budget_targets (category, monthly_amount) VALUES (?, ?) "
        "ON CONFLICT(category) DO UPDATE SET monthly_amount = excluded.monthly_amount",
        (category, amount),
    )
    conn.commit()
    conn.close()
