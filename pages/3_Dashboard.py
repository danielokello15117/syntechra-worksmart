import streamlit as st
from src.quality import assess,valid_metrics
st.title('Financial dashboard (preview)')
if 'df' not in st.session_state: st.info('Load data on the Upload page first.'); st.stop()
issues=assess(st.session_state.df)
m=valid_metrics(st.session_state.df,issues)
a,b,c,d=st.columns(4)
a.metric('Income (UGX)',f"{m['income']:,}")
b.metric('Expenses (UGX)',f"{m['expenses']:,}")
c.metric('Net movement (UGX)',f"{m['net']:,}")
d.metric('Unflagged rows',f"{m['count']:,}")
st.warning(f'{len(issues)} issue(s) detected. This conservative preview excludes all flagged rows, including review warnings. No cleaning or sign-off has occurred.')
st.info('This preview uses the original dataset. Use Financial explorer for reviewed, filtered records and PDF report for report export.')
