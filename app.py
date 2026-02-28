import uuid
import streamlit as st
import pandas as pd
import plotly.express as px
import db
from categories import CATEGORIES
from parsers import chase, topline

db.init_db()

st.set_page_config(page_title="Budget Tracker", layout="wide")
st.sidebar.title("Budget Tracker")
page = st.sidebar.radio("Navigate", ["Import Transactions", "Transactions", "Budget Overview"])

# ---------------------------------------------------------------------------
# Page: Import Transactions
# ---------------------------------------------------------------------------
if page == "Import Transactions":
    st.header("Import Transactions")

    account = st.selectbox("Select Account", ["Chase", "Topline CU"])
    uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

    if uploaded_file is not None:
        try:
            parser = chase if account == "Chase" else topline
            rows = parser.parse(uploaded_file)

            st.subheader(f"Preview ({len(rows)} transactions parsed)")
            preview_df = pd.DataFrame(rows)
            preview_df = preview_df[["date", "description", "amount", "category", "account"]]
            st.dataframe(preview_df, width='stretch', hide_index=True)

            if st.button("Import Transactions"):
                batch_id = str(uuid.uuid4())
                inserted, skipped = db.insert_transactions(rows, batch_id)
                st.success(f"Imported **{inserted}** new transactions. Skipped **{skipped}** duplicates.")
        except Exception as e:
            st.error(f"Error parsing file: {e}")

    st.divider()
    st.subheader("Recent Imports")
    imports_df = db.get_recent_imports()
    if imports_df.empty:
        st.info("No imports yet.")
    else:
        for _, imp in imports_df.iterrows():
            col1, col2 = st.columns([4, 1])
            col1.write(f"{imp['timestamp']}  —  **{imp['account']}**  ({imp['count']} transactions)")
            if col2.button("Undo", key=f"undo_{imp['id']}"):
                db.delete_import(imp["id"])
                st.success("Import removed.")
                st.rerun()

# ---------------------------------------------------------------------------
# Page: Transactions
# ---------------------------------------------------------------------------
elif page == "Transactions":
    st.header("Transactions")

    months = db.get_available_months()
    if not months:
        st.info("No transactions yet. Import some data first.")
    else:
        col1, col2, col3, col4, col5 = st.columns([1, 2, 1, 1, 1])
        with col1:
            selected_month = st.selectbox("Month", ["All"] + months)
        with col2:
            search = st.text_input("Search description")
        with col3:
            category_filter = st.selectbox("Category", ["All"] + CATEGORIES + ["Uncategorized"])
        with col4:
            account_filter = st.selectbox("Account", ["All", "Chase", "Topline CU"])
        with col5:
            sort_by = st.selectbox("Sort by", ["Date", "Amount: High to Low", "Amount: Low to High"])

        month_filter = None if selected_month == "All" else selected_month
        search_filter = search.strip() if search.strip() else None
        cat_filter = None if category_filter == "All" else category_filter
        acct_filter = None if account_filter == "All" else account_filter
        txn_df = db.get_transactions(month=month_filter, search=search_filter, category=cat_filter, account=acct_filter)

        if sort_by == "Amount: High to Low":
            txn_df = txn_df.sort_values("amount", ascending=False)
        elif sort_by == "Amount: Low to High":
            txn_df = txn_df.sort_values("amount", ascending=True)

        if txn_df.empty:
            st.info("No transactions found for the selected filters.")
        else:
            # Bulk actions
            st.subheader("Bulk Actions")
            bulk_col1, bulk_col2, bulk_col3, bulk_col4 = st.columns([2, 1, 1, 1])
            with bulk_col1:
                selected_ids = st.multiselect(
                    "Select transactions by ID",
                    options=txn_df["id"].tolist(),
                    format_func=lambda x: f"#{x} - {txn_df.loc[txn_df['id'] == x, 'description'].iloc[0][:50]}",
                )
            with bulk_col2:
                bulk_category = st.selectbox("Assign category", CATEGORIES, key="bulk_cat")
            with bulk_col3:
                st.write("")
                st.write("")
                if st.button("Apply to Selected") and selected_ids:
                    db.bulk_update_category(selected_ids, bulk_category)
                    st.rerun()
            with bulk_col4:
                st.write("")
                st.write("")
                if st.button("Delete Selected") and selected_ids:
                    db.delete_transactions(selected_ids)
                    st.success(f"Deleted {len(selected_ids)} transaction(s).")
                    st.rerun()

            # Transaction table with inline editing
            st.subheader("All Transactions")
            for _, row in txn_df.iterrows():
                cols = st.columns([1.2, 3, 1.2, 2])
                cols[0].write(row["date"])
                cols[1].write(row["description"])
                cols[2].write(f"${row['amount']:,.2f}")
                cols[3].selectbox(
                    "Category",
                    CATEGORIES + [""],
                    index=CATEGORIES.index(row["category"]) if row["category"] in CATEGORIES else len(CATEGORIES),
                    key=f"cat_{row['id']}",
                    label_visibility="collapsed",
                )

            if st.button("Save All Changes"):
                saved = 0
                for _, row in txn_df.iterrows():
                    new_cat = st.session_state.get(f"cat_{row['id']}", row["category"] or "")
                    db_cat = row["category"] or ""
                    if new_cat != db_cat:
                        db.update_category(row["id"], new_cat if new_cat else None)
                        saved += 1
                if saved:
                    st.success(f"Saved {saved} change(s).")
                    st.rerun()
                else:
                    st.info("No changes to save.")

# ---------------------------------------------------------------------------
# Page: Budget Overview
# ---------------------------------------------------------------------------
elif page == "Budget Overview":
    st.header("Budget Overview")

    months = db.get_available_months()
    if not months:
        st.info("No transactions yet. Import some data first.")
    else:
        selected_month = st.selectbox("Month", months)

        # Budget Targets
        with st.expander("Set Monthly Budget Targets"):
            targets = db.get_budget_targets()
            expense_cats = [c for c in CATEGORIES if c not in ("Income", "Transfer")]
            t_cols = st.columns(3)
            for i, cat in enumerate(expense_cats):
                current = targets.get(cat, 0.0)
                t_cols[i % 3].number_input(
                    cat, value=current, min_value=0.0, step=50.0, key=f"budget_{cat}"
                )
            if st.button("Save Budget Targets"):
                for cat in expense_cats:
                    val = st.session_state.get(f"budget_{cat}", 0.0)
                    db.set_budget_target(cat, val)
                st.success("Budget targets saved.")
                st.rerun()

        summary = db.get_monthly_summary(selected_month)

        if summary.empty:
            st.info("No transactions for this month.")
        else:
            # Income vs Expenses
            income = summary.loc[summary["total"] > 0, "total"].sum()
            expenses = summary.loc[summary["total"] < 0, "total"].sum()
            met1, met2, met3 = st.columns(3)
            met1.metric("Income", f"${income:,.2f}")
            met2.metric("Expenses", f"${abs(expenses):,.2f}")
            met3.metric("Net", f"${income + expenses:,.2f}")

            # Bar chart of spending by category (expenses only)
            expense_df = summary[summary["total"] < 0].copy()
            if not expense_df.empty:
                expense_df["total"] = expense_df["total"].abs()
                expense_df["category"] = expense_df["category"].fillna("Uncategorized")
                fig = px.bar(
                    expense_df.sort_values("total", ascending=True),
                    x="total",
                    y="category",
                    orientation="h",
                    title=f"Spending by Category - {selected_month}",
                    labels={"total": "Amount ($)", "category": ""},
                    text="total",
                )
                fig.update_traces(texttemplate="$%{text:,.2f}", textposition="outside")
                fig.update_layout(yaxis=dict(categoryorder="total ascending"))
                st.plotly_chart(fig, width='stretch')

            # Category breakdown with budget targets
            st.subheader("Category Breakdown")
            targets = db.get_budget_targets()
            detail = summary.copy()
            detail["category"] = detail["category"].fillna("Uncategorized")
            detail.columns = ["Category", "Actual", "# Transactions"]
            detail["Budget"] = detail["Category"].map(lambda c: targets.get(c, 0.0))
            detail["Remaining"] = detail.apply(
                lambda r: (r["Budget"] - abs(r["Actual"])) if r["Budget"] > 0 and r["Actual"] < 0 else None,
                axis=1,
            )
            detail["Actual"] = detail["Actual"].map(lambda x: f"${x:,.2f}")
            detail["Budget"] = detail["Budget"].map(lambda x: f"${x:,.2f}" if x > 0 else "—")
            detail["Remaining"] = detail["Remaining"].map(lambda x: f"${x:,.2f}" if x is not None else "—")
            detail = detail[["Category", "Budget", "Actual", "Remaining", "# Transactions"]]
            st.dataframe(detail, width='stretch', hide_index=True)

        # Month-over-month comparison
        st.subheader("Month-over-Month Comparison")
        comp_df = db.get_monthly_comparison()
        if not comp_df.empty:
            expense_comp = comp_df[comp_df["total"] < 0].copy()
            if not expense_comp.empty:
                expense_comp["total"] = expense_comp["total"].abs()
                expense_comp["category"] = expense_comp["category"].fillna("Uncategorized")
                fig2 = px.bar(
                    expense_comp,
                    x="month",
                    y="total",
                    color="category",
                    title="Monthly Spending by Category",
                    labels={"total": "Amount ($)", "month": "Month", "category": "Category"},
                    barmode="stack",
                )
                st.plotly_chart(fig2, width='stretch')
