import streamlit as st
from src.analytics import financial_view,totals
from src.quality import assess
from src.reporting import generate_report
st.title('Export financial PDF report')
if 'df' not in st.session_state: st.info('Load a dataset first.'); st.stop()
df=st.session_state.get('working',st.session_state.df)
excluded=st.session_state.get('excluded',[])
issues=assess(df)
st.caption('Report excludes unresolved flagged rows and manually excluded rows.')
title=st.text_input('Report title','Financial Activity Report',max_chars=120)
period=st.text_input('Period label','2026 | Eligible records',max_chars=120)
include_narrative=st.checkbox('Include a manually reviewed narrative')
narrative=st.text_area('Reviewed narrative',max_chars=2500) if include_narrative else None
view=financial_view(df,excluded)
m=totals(view)
st.write(f"Eligible records: **{m['count']}** | Income: **UGX {m['income']:,.0f}** | Expenses: **UGX {m['expenses']:,.0f}**")
if st.button('Generate PDF'):
    try:
        st.session_state['pdf_bytes']=generate_report(view,title=title or 'Financial Activity Report',period=period or 'Unspecified',issue_count=len(issues),excluded_count=len(excluded),narrative=narrative)
        st.success('PDF prepared.')
    except Exception as exc: st.error(f'Unable to generate report: {exc}')
if 'pdf_bytes' in st.session_state:
    st.download_button('Download PDF report',st.session_state['pdf_bytes'],file_name='worksmart_financial_report.pdf',mime='application/pdf')
