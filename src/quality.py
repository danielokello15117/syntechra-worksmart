"""Read-only quality assessment. No corrections are applied automatically."""
import math
import re
import pandas as pd

REQUIRED = ['transaction_id','transaction_date','transaction_type','category','amount_ugx','currency']
VALID_TYPES = {'income','expense'}
KNOWN_CATEGORIES = {'Sales','Consulting','Training','Rent','Transport','Utilities','Supplies','Software','Marketing'}

def assess(df: pd.DataFrame, expected_year: int | None = 2026) -> pd.DataFrame:
    problems = []
    absent = [c for c in REQUIRED if c not in df.columns]
    if absent:
        return pd.DataFrame([{'csv_row':'All','field':', '.join(absent),'issue':'Missing required column','value':''}])
    ids = df['transaction_id'].astype('string').str.strip()
    duplicates = ids.ne('') & ids.notna() & ids.duplicated(keep=False)
    for index, (_, row) in enumerate(df.iterrows()):
        csv_row = index + 2  # header is line 1
        def add(field, issue):
            problems.append({'csv_row':csv_row,'field':field,'issue':issue,'value':str(row[field]) if pd.notna(row[field]) else ''})
        for field in REQUIRED:
            if pd.isna(row[field]) or str(row[field]).strip() == '':
                add(field,'Missing value')
        if duplicates.iloc[index]: add('transaction_id','Duplicate identifier (review; do not auto-delete)')
        date = str(row['transaction_date']).strip()
        if date and date.lower() != 'nan':
            parsed = pd.to_datetime(date, format='%Y-%m-%d', errors='coerce')
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date) or pd.isna(parsed): add('transaction_date','Invalid or non-ISO date')
            elif str(row['transaction_date']) != date: add('transaction_date','Nonstandard ISO date spacing')
            elif expected_year is not None and parsed.year != expected_year: add('transaction_date',f'Outside expected reporting year {expected_year}')
        typ = str(row['transaction_type']).strip().lower()
        if typ and typ != 'nan' and typ not in VALID_TYPES: add('transaction_type','Unknown transaction type')
        elif typ in VALID_TYPES and str(row['transaction_type']) != typ: add('transaction_type','Nonstandard transaction type casing/spacing')
        raw_cat = str(row['category']) if pd.notna(row['category']) else ''
        if raw_cat.strip():
            if raw_cat not in KNOWN_CATEGORIES:
                if raw_cat.strip().casefold() in {x.casefold() for x in KNOWN_CATEGORIES}: add('category','Nonstandard category casing/spacing')
                else: add('category','Unknown category')
        amt = str(row['amount_ugx']).strip()
        if amt and amt.lower() != 'nan':
            numeric = pd.to_numeric(amt,errors='coerce')
            if pd.isna(numeric) or not math.isfinite(numeric): add('amount_ugx','Nonnumeric amount')
            elif numeric > 10**12: add('amount_ugx','Amount exceeds supported UGX magnitude')
            elif numeric < 0: add('amount_ugx','Negative amount; expected nonnegative magnitude')
            elif numeric == 0: add('amount_ugx','Zero amount; review')
            elif numeric % 1 != 0: add('amount_ugx','Fractional UGX amount; review rounding policy')
        curr = str(row['currency']).strip()
        if curr and curr.lower() != 'nan' and str(row['currency']) != 'UGX': add('currency','Unexpected currency; do not mix totals')
    return pd.DataFrame(problems,columns=['csv_row','field','issue','value'])

def valid_metrics(df: pd.DataFrame, issues: pd.DataFrame) -> dict:
    """Conservative metrics: exclude all rows with issues, including warnings."""
    if any(c not in df.columns for c in REQUIRED): return {'income':0,'expenses':0,'net':0,'count':0}
    flagged = set(pd.to_numeric(issues.get('csv_row',pd.Series(dtype='object')),errors='coerce').dropna().astype(int))
    clean = df.iloc[[i for i in range(len(df)) if i+2 not in flagged]].copy()
    clean['amount_ugx'] = pd.to_numeric(clean['amount_ugx'],errors='raise').astype('int64')
    income = clean.loc[clean['transaction_type']=='income','amount_ugx'].sum()
    expenses = clean.loc[clean['transaction_type']=='expense','amount_ugx'].sum()
    return {'income':int(income),'expenses':int(expenses),'net':int(income-expenses),'count':len(clean)}
