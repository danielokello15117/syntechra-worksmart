import streamlit as st
from src.quality import assess
st.title('Data quality')
if 'df' not in st.session_state: st.info('Load data on the Upload page first.'); st.stop()
issues=assess(st.session_state.df)
st.session_state['issues']=issues
st.metric('Detected issues',len(issues))
if len(issues):
    st.dataframe(issues,use_container_width=True)
    st.download_button('Download issue log CSV',issues.to_csv(index=False),file_name='quality_issues.csv',mime='text/csv')
else: st.success('No issues detected by the current checks.')
st.caption('Issues are not fixed automatically. Duplicate identifiers are flagged for manual review.')
