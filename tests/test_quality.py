from pathlib import Path
import pandas as pd
from src.quality import assess,valid_metrics

def test_fixture_quality():
    path=Path(__file__).resolve().parents[1]/'sample_data'/'synthetic_transactions.csv'
    df=pd.read_csv(path,dtype='string')
    issues=assess(df)
    assert len(df)==300
    for row in [13,27,41,59,78,97,121,122,177,203,242]:
        assert row in set(issues.csv_row),f'Expected CSV line {row}'
    m=valid_metrics(df,issues)
    assert m['income']>=0 and m['expenses']>=0
    assert m['net']==m['income']-m['expenses']
