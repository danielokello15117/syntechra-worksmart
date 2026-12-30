"""Non-destructive, explicit cleaning operations with audit entries."""
import pandas as pd
from src.quality import KNOWN_CATEGORIES, REQUIRED, assess

CANONICAL = {c.casefold(): c for c in KNOWN_CATEGORIES}

def suggest(df):
    proposals=[]
    for idx,row in df.iterrows():
        cat=row.get('category')
        if pd.notna(cat) and str(cat) not in KNOWN_CATEGORIES:
            candidate=CANONICAL.get(str(cat).strip().casefold())
            if candidate:
                proposals.append({'row_index':idx,'csv_line':idx+2,'field':'category','old':str(cat),'new':candidate,'reason':'Normalize category case/whitespace'})
        typ=row.get('transaction_type')
        if pd.notna(typ) and str(typ).strip().lower() in {'income','expense'} and str(typ)!=str(typ).strip().lower():
            proposals.append({'row_index':idx,'csv_line':idx+2,'field':'transaction_type','old':str(typ),'new':str(typ).strip().lower(),'reason':'Normalize type case/whitespace'})
        currency=row.get('currency')
        if pd.notna(currency) and str(currency).strip().upper()=='UGX' and str(currency)!='UGX':
            proposals.append({'row_index':idx,'csv_line':idx+2,'field':'currency','old':str(currency),'new':'UGX','reason':'Normalize currency case/whitespace'})
    return pd.DataFrame(proposals,columns=['row_index','csv_line','field','old','new','reason'])

def apply_changes(original, changes):
    """changes is list of (zero-based index, column, expected_old, replacement). Atomic validation."""
    result=original.copy(deep=True)
    audit=[]
    for idx,col,old,new in changes:
        if idx not in result.index or col not in result.columns:
            raise ValueError('Unknown row or column')
        current=result.at[idx,col]
        actual='' if pd.isna(current) else str(current)
        if actual != old: raise ValueError(f'Stale value at row {idx+2}, {col}')
        if col=='transaction_id' and not str(new).strip(): raise ValueError('Transaction ID cannot be blank')
        result.at[idx,col]=str(new)
        audit.append({'csv_line':idx+2,'field':col,'old':old,'new':str(new)})
    return result,pd.DataFrame(audit,columns=['csv_line','field','old','new'])

def analysis_rows(df,excluded=(),expected_year=2026):
    """Rows with any unresolved quality issue are omitted, as are explicitly excluded rows."""
    if any(col not in df.columns for col in REQUIRED):
        return df.iloc[0:0].copy()
    issues=assess(df,expected_year)
    bad=set(pd.to_numeric(issues['csv_row'],errors='coerce').dropna().astype(int)) | {i+2 for i in excluded}
    return df.iloc[[i for i in range(len(df)) if i+2 not in bad]].copy()
