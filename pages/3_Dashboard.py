import streamlit as st
from src.ui_analysis import active_analysis, show_metrics, show_charts

st.title("Financial dashboard")
st.caption("Reliable financial indicators computed from reviewed, eligible UGX transactions.")
view, metrics, period, signature = active_analysis(controls=True)
show_metrics(metrics, period)
show_charts(view)
st.download_button("Export filtered eligible transactions",view.drop(columns=["month","signed_amount"]).to_csv(index=False),file_name="eligible_transactions.csv",mime="text/csv")
st.caption("Your confirmed filters are shared with Financial explorer, Claude narrative and PDF report.")
