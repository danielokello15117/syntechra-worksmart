import pandas as pd
from src.cleaning import analysis_rows

def financial_view(df, excluded=(), categories=None, start=None, end=None):
    clean=analysis_rows(df,excluded)
    if clean.empty:
        return clean.assign(month=pd.Series(dtype='str'),signed_amount=pd.Series(dtype='float64'))
    clean['transaction_date']=pd.to_datetime(clean['transaction_date'],format='%Y-%m-%d',errors='coerce')
    clean['amount_ugx']=pd.to_numeric(clean['amount_ugx'],errors='coerce')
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
    return {'income':float(income),'expenses':float(expense),'net':float(income-expense),'count':len(view)}
