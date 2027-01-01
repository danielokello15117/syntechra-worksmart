import streamlit as st
from src.ui_analysis import active_analysis, show_metrics, show_dashboard_workspace
from src.ui_components import page_heading
from src.claude import build_payload, deterministic_summary

page_heading("Financial dashboard", "Review income, expenses and transaction activity from eligible UGX records.")
view, metrics, period, signature = active_analysis(controls=True)
show_metrics(metrics, period)
show_dashboard_workspace(view)
with st.container(border=True):
    st.subheader("Financial insights")
    st.caption("Rule-based analysis · No API key required")
    st.write(deterministic_summary(build_payload(view, metrics)))
st.download_button("Export filtered eligible transactions", view.drop(columns=["month", "signed_amount"]).to_csv(index=False), file_name="eligible_transactions.csv", mime="text/csv")
st.caption("Confirmed filters also apply to Financial explorer, Claude narrative and PDF report.")
