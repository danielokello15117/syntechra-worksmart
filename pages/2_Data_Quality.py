import streamlit as st
from src.ui_components import page_heading
from src.quality import assess
page_heading("Data quality", "Inspect and resolve issues before including transactions in financial analysis.")
if "df" not in st.session_state:
    st.info("Load data on the Upload page first.")
    st.stop()
original = st.session_state.df
work = st.session_state.get("working", original)
year = st.session_state.get("expected_year", 2026)
issues = assess(work, year)
initial = assess(original, year)
st.session_state["issues"] = issues
a, b, c = st.columns(3)
a.metric("Original issue entries", len(initial))
b.metric("Unresolved issue entries", len(issues))
c.metric("Affected records", issues.csv_row.nunique())
st.caption("Rows are data-record numbers plus one header row, not physical text lines for multiline CSV fields.")
if len(issues):
    st.dataframe(issues, use_container_width=True)
    st.download_button("Download issue log CSV", issues.to_csv(index=False), file_name="quality_issues.csv", mime="text/csv")
else:
    st.success("No issues detected by the current checks.")
st.caption("No automatic corrections. Review duplicate identifiers, invalid amounts and currencies on Review and clean.")
