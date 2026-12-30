from datetime import date
import pandas as pd
import streamlit as st
from src.ui_components import page_heading
from src.productivity import calculate_timing
page_heading("Productivity tracker", "Record real observed task durations. No timings are automatically inferred.")
with st.form("tracker"):
    task=st.text_input("Task name",max_chars=120)
    day=st.date_input("Task date",value=date.today())
    manual=st.number_input("Manual duration (minutes)",min_value=0.0,value=0.0,step=1.0)
    assisted=st.number_input("WorkSmart duration (minutes)",min_value=0.0,value=0.0,step=1.0)
    notes=st.text_area("Notes (optional)",max_chars=500)
    confirmed=st.checkbox("These are observed durations")
    submitted=st.form_submit_button("Record and calculate")
if submitted:
    if not task.strip() or not confirmed:
        st.error("Enter a task name and confirm these durations were observed.")
    else:
        timing=calculate_timing(manual,assisted)
        st.session_state.setdefault("timings",[]).append({"task":task.strip(),"date":day.isoformat(),"notes":notes,**timing})
records=st.session_state.get("timings",[])
if records:
    latest=records[-1]
    left,right=st.columns(2)
    left.metric("Time difference (minutes)",f'{latest["difference_minutes"]:.1f}')
    right.metric("Time reduction",f'{latest["reduction_pct"]:.1f}%' if latest["reduction_pct"] is not None else "N/A")
    frame=pd.DataFrame(records)
    st.dataframe(frame,use_container_width=True)
    st.download_button("Download observed task log",frame.to_csv(index=False),file_name="task_timings.csv",mime="text/csv")
    if st.button("Clear session timing log"):
        st.session_state["timings"]=[]
        st.rerun()
st.caption("Session-only record; download a copy before closing or refreshing the session.")
