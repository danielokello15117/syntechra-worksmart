import pandas as pd
import streamlit as st
from src.ui_components import page_heading
from src.cleaning import suggest,apply_changes
from src.quality import assess
from src.ingestion import export_xlsx
from src.workflow import invalidate_review
page_heading("Review and clean data", "Approve changes explicitly or exclude records without deleting them.")
if 'df' not in st.session_state: st.info('Load a dataset first.'); st.stop()
if 'working' not in st.session_state: st.session_state.working=st.session_state.df.copy(deep=True)
if 'audit' not in st.session_state: st.session_state.audit=[]
if 'excluded' not in st.session_state: st.session_state.excluded=[]
work=st.session_state.working
revision=st.session_state.get("revision",0)
review=st.session_state.get("review_revision",0)
year=st.session_state.get("expected_year",2026)
issues=assess(work,year)
st.metric('Unresolved issues',len(issues))
proposals=suggest(work)
st.subheader('Suggested safe normalizations')
st.caption('Suggestions are never applied automatically. Select the ones you approve.')
if not proposals.empty:
    edited=st.data_editor(proposals.assign(approve=False),disabled=['row_index','csv_line','field','old','new','reason'],hide_index=True,use_container_width=True,key=f'suggestion_editor-{revision}-{review}')
    if st.button('Apply approved suggestions'):
        selected=edited[edited['approve']==True]
        changes=[(int(r.row_index),r.field,r.old,r.new) for r in selected.itertuples()]
        if changes:
            try:
                st.session_state.working,log=apply_changes(work,changes)
                st.session_state.audit.extend(log.to_dict('records'))
                invalidate_review(st.session_state)
                st.rerun()
            except ValueError as exc: st.error(str(exc))
else: st.success('No safe normalizations to suggest.')
st.subheader('Manual correction')
st.caption('Edit one cell at a time. Ambiguous missing values and duplicate IDs require human judgment.')
if len(work):
    row=st.number_input('CSV line number (header is line 1)',min_value=2,max_value=len(work)+1,value=2,step=1,key=f'row-{revision}')
    field=st.selectbox('Field',list(work.columns),key=f'field-{revision}')
    current=work.at[row-2,field]
    st.code('Current: '+('MISSING' if pd.isna(current) else str(current)))
    with st.form(f'manual_fix-{revision}-{review}'):
        replacement=st.text_input('Replacement value')
        apply=st.form_submit_button('Apply this correction')
    if apply:
        old='' if pd.isna(current) else str(current)
        try:
            st.session_state.working,log=apply_changes(work,[(row-2,field,old,replacement)])
            st.session_state.audit.extend(log.to_dict('records'))
            invalidate_review(st.session_state)
            st.rerun()
        except ValueError as exc: st.error(str(exc))
st.subheader('Exclude rows from analysis (without deleting)')
choices=list(range(2,len(work)+2))
selected=st.multiselect('CSV lines to exclude',choices,default=[i+2 for i in st.session_state.excluded if i+2 in choices],help='Excluded rows remain in the cleaned export; exclusion is recorded separately.',key=f'exclusion-{revision}-{review}')
new_exclusions=[i-2 for i in selected]
if new_exclusions != st.session_state.excluded:
    log=st.session_state.get('exclusion_audit',[])
    old=set(st.session_state.excluded); new=set(new_exclusions)
    log.extend({'csv_line':i+2,'action':'excluded'} for i in sorted(new-old))
    log.extend({'csv_line':i+2,'action':'restored'} for i in sorted(old-new))
    st.session_state.exclusion_audit=log
    st.session_state.excluded=new_exclusions
    invalidate_review(st.session_state)
    st.rerun()
st.subheader('Review results')
st.dataframe(issues,use_container_width=True)
st.download_button('Download reviewed dataset (CSV)',work.to_csv(index=False).encode('utf-8'),file_name='reviewed_transactions.csv',mime='text/csv')
st.download_button('Download reviewed dataset (XLSX)',export_xlsx(work),file_name='reviewed_transactions.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
st.download_button('Download unresolved issue log',issues.to_csv(index=False),file_name='quality_issues.csv',mime='text/csv')
if st.session_state.get('exclusion_audit'):
    st.download_button('Download exclusion audit',pd.DataFrame(st.session_state.exclusion_audit).to_csv(index=False),file_name='exclusion_audit.csv',mime='text/csv')
if st.session_state.audit:
    st.download_button('Download correction audit log',pd.DataFrame(st.session_state.audit).to_csv(index=False),file_name='correction_audit.csv',mime='text/csv')
if st.button('Reset all corrections and exclusions'):
    st.session_state.working=st.session_state.df.copy(deep=True)
    st.session_state.audit=[]
    st.session_state.excluded=[]
    st.session_state.exclusion_audit=[]
    invalidate_review(st.session_state)
    st.rerun()
st.caption('Original uploaded bytes are kept in session memory and never overwritten. CSV may contain untrusted cell text; prefer the formula-safe XLSX export. Downloads contain reviewed values; flagged rows remain until corrected.')
