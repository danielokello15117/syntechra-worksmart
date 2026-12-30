from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import json
import pandas as pd
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest
from src.ingestion import read_upload, sheet_names, map_fields, default_mapping, export_xlsx, IngestionError, MAX_BYTES
from src.quality import assess
from src.workflow import activate_dataset, invalidate_review
from src.analytics import financial_view, analysis_snapshot, chart_data, totals
from src.claude import ClaudeConfig, ClaudeError, build_payload, deterministic_summary, generate_narrative, review_warnings
from src.productivity import calculate_timing
from src.reporting import generate_report
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = b"id,date,type,category,amount,notes,currency\nT1,2026-01-01,income,Sales,1000,private memo,UGX\nT2,2026-02-01,expense,Rent,300,do not transmit,UGX\n"

@pytest.fixture
def mapped():
    src = read_upload("example.csv", RAW)
    return map_fields(src, default_mapping(src.columns))

@pytest.fixture
def sample():
    return pd.read_csv(ROOT/"sample_data"/"synthetic_transactions.csv", dtype="string")

@pytest.mark.parametrize("name,raw", [
    ("unsupported.txt", RAW), ("empty.csv", b""), ("binary.csv", b"\x00\xff"),
    ("malformed.csv", b"a,b\n1,2,3"), ("duplicate.csv", b"a,a\n1,2"),
    ("corrupt.xlsx", b"not a workbook"), ("invalid.csv", b"a\n\"bad"), ("headers.csv", b"a,b"),
    ("too-large.csv", b"x"*(MAX_BYTES+1)),
])
def test_bad_uploads(name,raw):
    with pytest.raises(IngestionError):
        read_upload(name,raw)

def test_mapping_and_alternate_headers(mapped):
    assert mapped.transaction_id.tolist() == ["T1","T2"]
    assert totals(financial_view(mapped)) == {"income":1000,"expenses":300,"net":700,"count":2}
    source=read_upload("sample.csv",RAW)
    mapping=default_mapping(source.columns)
    with pytest.raises(IngestionError,match="required fields"): map_fields(source,{**mapping,"currency":None})
    with pytest.raises(IngestionError,match="multiple"): map_fields(source,{**mapping,"category":"type"})

def test_excel_sheet_and_formula_safe_export(mapped):
    raw=BytesIO()
    with pd.ExcelWriter(raw,engine="openpyxl") as writer:
        pd.DataFrame({"other":[1]}).to_excel(writer,sheet_name="Readme",index=False)
        mapped.to_excel(writer,sheet_name="Transactions",index=False)
    assert sheet_names("test.xlsx",raw.getvalue())==["Readme","Transactions"]
    assert read_upload("test.xlsx",raw.getvalue(),"Transactions").equals(mapped)
    with pytest.raises(IngestionError):read_upload("test.xlsx",raw.getvalue(),"Missing")
    mapped.loc[0,"description"]="=1+1"
    workbook=load_workbook(BytesIO(export_xlsx(mapped)))
    cell=workbook.active["F2"]
    assert cell.value=="=1+1" and cell.data_type=="s"

def test_new_dataset_resets_all_analysis_state_and_preserves_original(mapped):
    state={"working":mapped.copy(),"audit":[1],"excluded":[1],"pdf_bytes":b"old","ai_review":{"old":True},"filters":{"start":1}}
    activate_dataset(state,mapped,raw=RAW,name="example.csv",expected_year=None)
    assert state["source_hash"]==sha256(RAW).hexdigest()
    assert state["original_bytes"]==RAW
    assert not set(state)&{"working","audit","excluded","pdf_bytes","ai_review","filters"}
    state["df"].loc[0,"description"]="changed"
    assert mapped.loc[0,"description"]=="private memo"
    state["ai_review"]={"signature":"old"}; invalidate_review(state); assert "ai_review" not in state

def test_strict_types_currency_date_and_year_policy(mapped):
    frame=mapped.copy()
    frame.loc[0,"transaction_type"]=" Income "
    frame.loc[1,"currency"]=" UGX "
    assert assess(frame).csv_row.nunique()==2
    frame=mapped.copy(); frame.loc[0,"amount_ugx"]="inf"; frame.loc[1,"transaction_date"]="2026-1-1"
    assert assess(frame).csv_row.nunique()==2
    frame=mapped.copy(); frame.loc[0,"transaction_date"]="2025-01-01"
    assert len(financial_view(frame))==1
    assert len(financial_view(frame,expected_year=None))==2

def test_chart_pdf_and_filter_reconciliation(sample):
    view,m=analysis_snapshot(sample,excluded=[0,11],categories=["Sales","Rent"],start="2026-01-01",end="2026-06-30")
    monthly,expenses,volume=chart_data(view)
    assert monthly.amount_ugx.sum()==m["income"]+m["expenses"]
    assert expenses.amount_ugx.sum()==m["expenses"]
    assert volume.transactions.sum()==m["count"]
    assert m["count"]+m["excluded_union"]+m["filtered_out"]==m["source_rows"]
    assert m["flagged_rows"]==22 and m["issue_entries"]==26
    text=" ".join(x.extract_text() for x in PdfReader(BytesIO(generate_report(view,issue_count=m["issue_entries"],excluded_count=m["explicit_exclusions"],flagged_count=m["flagged_rows"],excluded_union=m["excluded_union"],filtered_out=m["filtered_out"]))).pages)
    assert f'{m["income"]:,.0f}' in text and str(m["count"]) in text

def test_aggregate_only_claude_and_opt_in(mapped):
    view,m=analysis_snapshot(mapped)
    payload=build_payload(view,m)
    wire=json.dumps(payload)
    assert not any(x in wire for x in ["private memo","do not transmit","T1","T2","transaction_id","description"])
    assert "UGX" in deterministic_summary(payload)
    calls=[]
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text",text="Income was UGX 1,000 and expenses UGX 300.")],stop_reason="end_turn")
    client=SimpleNamespace(messages=SimpleNamespace(create=create))
    cfg=ClaudeConfig(True,"test-secret","test-model")
    with pytest.raises(ClaudeError,match="consent"): generate_narrative(payload,cfg,client=client)
    with pytest.raises(ClaudeError,match="disabled"): generate_narrative(payload,ClaudeConfig(False,"",""),consent=True,client=client)
    assert calls==[]
    text=generate_narrative(payload,cfg,consent=True,client=client)
    assert "1,000" in text and len(calls)==1
    assert json.loads(calls[0]["messages"][0]["content"])==payload
    assert not review_warnings(text,payload)
    assert review_warnings("Income was 999999 because of marketing.",payload)

def test_claude_error_is_safe(mapped):
    view,m=analysis_snapshot(mapped)
    def fail(**kwargs):raise RuntimeError("sensitive-private-token")
    client=SimpleNamespace(messages=SimpleNamespace(create=fail))
    with pytest.raises(ClaudeError) as error:
        generate_narrative(build_payload(view,m),ClaudeConfig(True,"secret","model"),consent=True,client=client)
    assert "sensitive-private-token" not in str(error.value)

def test_productivity():
    assert calculate_timing(0,5)["reduction_pct"] is None
    assert calculate_timing(10,15)["difference_minutes"]==-5
    assert calculate_timing(60,20)["reduction_pct"]==pytest.approx(66.6666667)
    with pytest.raises(ValueError):calculate_timing(float("inf"),10)

@pytest.mark.parametrize("page",["2_Data_Quality.py","3_Cleaning.py","3_Dashboard.py","4_Financial_Explorer.py","5_Claude_Narrative.py","5_PDF_Report.py"])
def test_loaded_pages_render(page,sample,monkeypatch):
    monkeypatch.delenv("WORKSMART_ENABLE_CLAUDE",raising=False)
    app=AppTest.from_file(str(ROOT/"pages"/page),default_timeout=30)
    app.session_state["df"]=sample
    app.run()
    assert not app.exception

def test_interactive_filters_and_pdf(mapped):
    app=AppTest.from_file(str(ROOT/"pages"/"3_Dashboard.py"),default_timeout=30)
    app.session_state["df"]=mapped
    app.run()
    assert not app.exception
    app.multiselect[0].set_value(["Rent"])
    next(x for x in app.button if x.label=="Apply filters").click().run()
    assert not app.exception and app.metric[3].value=="1"
    report=AppTest.from_file(str(ROOT/"pages"/"5_PDF_Report.py"),default_timeout=30)
    report.session_state["df"]=mapped
    report.session_state["filters"]=app.session_state["filters"]
    report.run()
    next(x for x in report.button if x.label=="Generate PDF").click().run()
    assert not report.exception
    assert b"%PDF"==report.session_state["pdf_bytes"][:4]
    assert report.metric[3].value=="1"
