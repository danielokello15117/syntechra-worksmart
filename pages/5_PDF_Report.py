from hashlib import sha256
import streamlit as st
from src.ui_components import page_heading
from src.ui_analysis import active_analysis, show_metrics
from src.reporting import generate_report
page_heading("Export financial PDF report", "Prepare a downloadable report from your confirmed selection.")
view, metrics, period, signature = active_analysis()
show_metrics(metrics, period)
st.caption("Uses exactly the same confirmed filters and validated records as the dashboard. To change them, return to Financial dashboard.")
title=st.text_input("Report title","Financial Activity Report",max_chars=120)
review=st.session_state.get("ai_review",{})
ai_available=review.get("signature")==signature
narrative=None
if ai_available:
    if st.checkbox("Include approved Claude narrative"):
        narrative=review["text"]
else:
    st.caption("No Claude narrative approved for this selection. Report generation does not require AI.")
if st.checkbox("Include a manually authored narrative",disabled=bool(narrative)) and not narrative:
    manual=st.text_area("Manually authored narrative",max_chars=2500)
    if st.checkbox("I reviewed this text against the current metrics"):
        narrative=manual.strip()
current_signature=sha256((signature+title+period+str(narrative)).encode()).hexdigest()
if st.button("Generate PDF",type="primary"):
    try:
        st.session_state.pdf_bytes=generate_report(view,title=title or "Financial Activity Report",period=period,issue_count=metrics["issue_entries"],excluded_count=metrics["explicit_exclusions"],flagged_count=metrics["flagged_rows"],excluded_union=metrics["excluded_union"],filtered_out=metrics["filtered_out"],narrative=narrative)
        st.session_state.pdf_signature=current_signature
        st.success("PDF prepared.")
    except (ValueError, TypeError):
        st.error("Unable to generate the report. Check the active data and report fields.")
if st.session_state.get("pdf_signature")==current_signature and "pdf_bytes" in st.session_state:
    st.download_button("Download PDF report",st.session_state.pdf_bytes,file_name="worksmart_financial_report.pdf",mime="application/pdf")
