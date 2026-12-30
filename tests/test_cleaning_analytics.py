from pathlib import Path
import pandas as pd
import pytest
from src.quality import assess
from src.cleaning import suggest,apply_changes,analysis_rows
from src.analytics import financial_view,totals

@pytest.fixture
def sample():
    return pd.read_csv(Path(__file__).resolve().parents[1]/'sample_data'/'synthetic_transactions.csv',dtype='string')

def test_all_edge_cases(sample):
    issues=assess(sample)
    expected={13:'Missing value',16:'Negative amount',27:'Invalid',32:'Zero amount',41:'Nonnumeric',45:'currency',59:'Missing value',63:'Unknown category',78:'Nonstandard',84:'Missing value',97:'Nonstandard',108:'Outside',121:'Duplicate',122:'Duplicate',143:'Fractional',177:'Missing value',189:'Unknown transaction',203:'Missing value',219:'Unknown category',242:'Invalid',261:'Nonnumeric',286:'currency'}
    for line,fragment in expected.items():
        found=issues.loc[issues.csv_row==line,'issue'].tolist()
        assert any(fragment.lower() in s.lower() for s in found),(line,found)

def test_suggestions_are_opt_in(sample):
    before=sample.copy(deep=True)
    proposals=suggest(sample)
    assert {78,97,286}.issubset(set(proposals.csv_line))
    assert sample.equals(before)
    first=proposals.iloc[0]
    revised,audit=apply_changes(sample,[(int(first.row_index),first.field,first.old,first.new)])
    assert revised.at[first.row_index,first.field]==first.new
    assert sample.equals(before)
    assert len(audit)==1

def test_stale_edit_rejected(sample):
    with pytest.raises(ValueError,match='Stale'):
        apply_changes(sample,[(0,'category','wrong','Sales')])

def test_cleaned_financial_view_and_filters(sample):
    view=financial_view(sample)
    assert len(view)<len(sample)
    assert set(view.currency)=={'UGX'}
    assert set(view.transaction_type).issubset({'income','expense'})
    result=totals(view)
    assert result['net']==result['income']-result['expenses']
    limited=financial_view(sample,categories=['Rent'],start='2026-01-01',end='2026-06-30')
    assert (limited.category=='Rent').all()
    assert (limited.transaction_date<=pd.Timestamp('2026-06-30')).all()
    assert len(limited)<=len(view)

def test_missing_columns_and_empty(sample):
    missing=sample.drop(columns=['currency'])
    assert 'Missing required column' in set(assess(missing).issue)
    assert analysis_rows(missing).empty
    assert totals(financial_view(sample,categories=[]))['count']==0
