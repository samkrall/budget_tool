# Budget Tracker

A personal budget tracking app built with Streamlit and SQLite. Import bank transaction CSVs, categorize spending, set monthly budgets, and visualize where your money goes.

## Features

- **Import transactions** from Chase and Topline Credit Union CSV exports
- **Auto-categorization** based on merchant keywords
- **Undo imports** — remove a batch of transactions if imported under the wrong account
- **Filter transactions** by month, account, category, or keyword search
- **Sort** by date or amount
- **Bulk category assignment** and inline editing with a single Save All button
- **Delete transactions** individually or in bulk
- **Monthly budget targets** per category
- **Budget Overview** with income/expense metrics, spending breakdown, and month-over-month comparison charts

## Setup

1. Clone the repo and install dependencies:

```bash
pip install -r requirements.txt
```

2. Run the app:

```bash
streamlit run app.py
```

## Project Structure

```
budget_tool/
├── app.py              # Streamlit UI
├── db.py               # SQLite database layer
├── categories.py       # Category list and auto-categorization rules
├── parsers/
│   ├── chase.py        # Chase CSV parser
│   └── topline.py      # Topline Credit Union CSV parser
└── data/               # SQLite database (gitignored)
```

## Adding a New Bank

Create a new parser in `parsers/` that implements a `parse(file) -> list[dict]` function. Each dict should have: `date`, `description`, `amount`, `category`, `account`, `original_description`, and `transaction_hash`. Then add the account to the selectbox in `app.py`.
