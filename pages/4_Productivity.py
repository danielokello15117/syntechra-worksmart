import streamlit as st
st.title('Productivity tracker')
st.caption('Enter observed durations; do not estimate impact as an established result.')
with st.form('tracker'):
    task=st.text_input('Task name',value='Prepare monthly report')
    manual=st.number_input('Manual duration (minutes)',min_value=0.0,value=60.0,step=1.0)
    assisted=st.number_input('WorkSmart duration (minutes)',min_value=0.0,value=20.0,step=1.0)
    submitted=st.form_submit_button('Calculate')
if submitted:
    delta=manual-assisted
    st.metric('Time saved (minutes)',f'{delta:.1f}')
    st.metric('Time reduction',f'{delta/manual*100:.1f}%' if manual>0 else 'N/A')
    st.caption('Illustrative calculation from entered durations; values are not automatically measured or saved.')
