from pathlib import Path
from io import BytesIO
import pandas as pd
import pytest
from pypdf import PdfReader
from src.analytics import financial_view,totals
from src.cleaning import apply_changes,analysis_rows
from src.reporting import generate_report

@pytest.fixture
def sample():
    return pd.read_csv(Path(__file__).resolve().parents[1]/'sample_data'/'synthetic_transactions.csv',dtype='string')

def test_pdf_content_reconciles(sample):
    view=financial_view(sample)
    pdf=generate_report(view,period='2026',issue_count=24)
    assert pdf[:5]==b'%PDF-'
    reader=PdfReader(BytesIO(pdf))
    text='\n'.join(page.extract_text() for page in reader.pages)
    assert '2026' in text and 'Financial overview' in text
    assert f"{totals(view)['income']:,.0f}" in text
    assert 'not an audited financial statement' in text

def test_empty_pdf(sample):
    view=financial_view(sample,categories=[])
    pdf=generate_report(view)
    assert 'No eligible transactions' in PdfReader(BytesIO(pdf)).pages[0].extract_text()

def test_reject_mixed_currency(sample):
    view=financial_view(sample).copy()
    view.loc[view.index[0],'currency']='USD'
    with pytest.raises(ValueError,match='UGX'): generate_report(view)

def test_narrative_escaped(sample):
    pdf=generate_report(financial_view(sample),narrative='<script>bad</script> & verified')
    assert b'%PDF-'==pdf[:5]

def test_changes_atomic_on_stale_second_edit(sample):
    original=sample.copy(deep=True)
    with pytest.raises(ValueError): apply_changes(sample,[(0,'category',str(sample.at[0,'category']),'Sales'),(1,'category','stale','Rent')])
    assert sample.equals(original)

def test_exclusion_changes_totals(sample):
    valid=financial_view(sample)
    first=int(valid.index[0]); excluded=financial_view(sample,excluded=[first])
    assert len(excluded)==len(valid)-1
    assert totals(excluded)['count']==totals(valid)['count']-1

def test_all_invalid_and_missing_columns(sample):
    invalid=sample.drop(columns=['currency'])
    assert analysis_rows(invalid).empty
    assert totals(financial_view(invalid))['count']==0

def test_duplicate_ids_both_excluded(sample):
    clean=analysis_rows(sample)
    assert 119 not in clean.index and 120 not in clean.index
