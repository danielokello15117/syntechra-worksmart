import pandas as pd
from src.cleaning import analysis_rows

def financial_view(df, excluded=(), categories=None, start=None, end=None, expected_year=2026):
    clean=analysis_rows(df,excluded,expected_year)
    if clean.empty:
        return clean.assign(month=pd.Series(dtype='str'),signed_amount=pd.Series(dtype='float64'))
    clean['transaction_date']=pd.to_datetime(clean['transaction_date'],format='%Y-%m-%d',errors='coerce')
    clean['amount_ugx']=pd.to_numeric(clean['amount_ugx'],errors='raise').astype('int64')
    if categories is not None: clean=clean[clean['category'].isin(categories)]
    if start is not None: clean=clean[clean['transaction_date']>=pd.Timestamp(start)]
    if end is not None: clean=clean[clean['transaction_date']<=pd.Timestamp(end)]
    clean=clean.copy()
    clean['month']=clean['transaction_date'].dt.strftime('%Y-%m')
    clean['signed_amount']=clean['amount_ugx'].where(clean['transaction_type']=='income',-clean['amount_ugx'])
    return clean

def totals(view):
    if view.empty: return {'income':0.0,'expenses':0.0,'net':0.0,'count':0}
    income=pd.to_numeric(view.loc[view['transaction_type']=='income','amount_ugx'],errors='coerce').sum()
    expense=pd.to_numeric(view.loc[view['transaction_type']=='expense','amount_ugx'],errors='coerce').sum()
    return {'income':int(income),'expenses':int(expense),'net':int(income-expense),'count':len(view)}


def chart_data(view):
    """All charts derive from exactly the same financial_view used for KPIs."""
    if view.empty:
        return (
            pd.DataFrame(columns=["month", "transaction_type", "amount_ugx"]),
            pd.DataFrame(columns=["category", "amount_ugx"]),
            pd.DataFrame(columns=["month", "transactions"]),
        )
    monthly = view.groupby(["month", "transaction_type"], as_index=False)["amount_ugx"].sum()
    expenses = view[view.transaction_type == "expense"].groupby("category", as_index=False)["amount_ugx"].sum()
    volume = view.groupby("month", as_index=False).size().rename(columns={"size": "transactions"})
    return monthly, expenses, volume


def analysis_snapshot(df, excluded=(), categories=None, start=None, end=None, expected_year=2026):
    """Shared filters, counts and aggregates for dashboard, narrative and report."""
    from src.quality import assess
    from src.cleaning import analysis_rows
    issues = assess(df, expected_year)
    valid = analysis_rows(df, excluded, expected_year)
    view = financial_view(df, excluded, categories, start, end, expected_year)
    flagged = set(pd.to_numeric(issues.csv_row, errors="coerce").dropna().astype(int))
    blocked = len(df) - len(valid)
    return view, {
        **totals(view),
        "issue_entries": len(issues),
        "flagged_rows": len(flagged) if "All" not in set(issues.csv_row) else len(df),
        "explicit_exclusions": len({int(i) for i in excluded if 0 <= i < len(df)}),
        "excluded_union": blocked,
        "filtered_out": len(valid) - len(view),
        "source_rows": len(df),
        "currency": "UGX",
    }
