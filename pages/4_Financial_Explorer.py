import streamlit as st
from src.ui_components import page_heading
from src.ui_analysis import active_analysis, show_metrics, show_charts
page_heading("Financial explorer", "Explore the active selection and compare hypothetical expense scenarios.")
view, metrics, period, signature = active_analysis(controls=True)
show_metrics(metrics, period)
show_charts(view)
st.subheader("Hypothetical expense reduction")
reduction=st.slider("Expense reduction (%)",0,50,10)
scenario=metrics["income"]-metrics["expenses"]*(1-reduction/100)
st.metric("Scenario net movement (UGX)",f"{scenario:,.0f}",delta=f'{scenario-metrics["net"]:,.0f} vs actual filtered data')
st.caption("Hypothetical scenario, not a forecast or measured savings.")
st.dataframe(view.drop(columns=["month","signed_amount"]),use_container_width=True)
st.download_button("Download filtered eligible transactions",view.drop(columns=["month","signed_amount"]).to_csv(index=False),file_name="eligible_transactions.csv",mime="text/csv")
