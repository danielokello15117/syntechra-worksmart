"""SYNTECHRA WorkSmart local-first application entry point."""

import streamlit as st

from src.ui_analysis import active_analysis, show_charts, show_metrics, show_recent_transactions
from src.ui_components import apply_design, load_demo, page_heading, sidebar_brand, sidebar_status

st.set_page_config(
    page_title="SYNTECHRA WorkSmart",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def home() -> None:
    page_heading("SYNTECHRA WorkSmart", "Financial overview · Review, analyse and report transaction data.")
    if "df" in st.session_state:
        view, metrics, period, _ = active_analysis()
        a, b = st.columns([3, 1])
        with a:
            st.caption(f"Active dataset: {st.session_state.get('original_name', 'Transactions')}")
        with b:
            st.page_link("pages/3_Dashboard.py", label="Open financial dashboard", icon=":material/arrow_forward:")
        show_metrics(metrics, period)
        show_charts(view)
        show_recent_transactions(view)
    else:
        st.markdown(
            '<div class="ws-hero"><div class="ws-eyebrow">Financial workspace</div>'
            '<h2>Make sense of your transaction data.</h2>'
            '<p>Review data quality, track income and expenses, and turn validated records into clear reports.</p></div>',
            unsafe_allow_html=True,
        )
        left, right = st.columns([3, 2])
        with left:
            with st.container(border=True):
                st.subheader("Try the demo")
                st.write("Explore 300 fictional UGX transactions with built-in data quality cases.")
                if st.button("Load bundled synthetic sample", type="primary", use_container_width=True):
                    load_demo()
                    st.rerun()
        with right:
            with st.container(border=True):
                st.subheader("Bring your own file")
                st.write("Map CSV or XLSX fields and review issues before analysis.")
                st.page_link("pages/1_Upload.py", label="Upload transactions", icon=":material/upload_file:")
        st.subheader("Your workflow")
        columns = st.columns(3)
        for column, title, description, target, icon in [
            (columns[0], "Data review", "Find flagged records and approve corrections.", "pages/2_Data_Quality.py", ":material/fact_check:"),
            (columns[1], "Financial analysis", "See cash movement, categories and trends.", "pages/3_Dashboard.py", ":material/monitoring:"),
            (columns[2], "Reporting", "Create a PDF of the active filtered analysis.", "pages/5_PDF_Report.py", ":material/picture_as_pdf:"),
        ]:
            with column, st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(description)
                st.page_link(target, label=title, icon=icon)
    st.caption("No API key is required for ingestion, cleaning, dashboarding, rule-based insights or PDF export.")
    st.warning("Prototype for evaluation with synthetic data. Financial calculations exclude flagged records and are not suitable for audited financial reporting.")


# Preserve existing page URLs and use the same native, accessible navigation controls.
groups = {
    "Workspace": [st.Page(home, title="Home", icon=":material/home:", default=True),
                  st.Page("pages/3_Dashboard.py", title="Financial dashboard", icon=":material/dashboard:", url_path="Dashboard"),
                  st.Page("pages/4_Financial_Explorer.py", title="Financial explorer", icon=":material/monitoring:", url_path="Financial_Explorer")],
    "Data management": [
        st.Page("pages/1_Upload.py", title="Upload", icon=":material/upload_file:", url_path="Upload"),
        st.Page("pages/2_Data_Quality.py", title="Data quality", icon=":material/fact_check:", url_path="Data_Quality"),
        st.Page("pages/3_Cleaning.py", title="Review and clean", icon=":material/edit_note:", url_path="Cleaning"),
    ],
    "Insights & reporting": [
        st.Page("pages/5_Claude_Narrative.py", title="Claude narrative", icon=":material/description:", url_path="Claude_Narrative"),
        st.Page("pages/5_PDF_Report.py", title="PDF report", icon=":material/picture_as_pdf:", url_path="PDF_Report"),
        st.Page("pages/4_Productivity.py", title="Productivity tracker", icon=":material/timer:", url_path="Productivity"),
    ],
}
navigation = st.navigation(groups, position="hidden")
apply_design()
with st.sidebar:
    sidebar_brand()
    for section, pages in groups.items():
        st.markdown(f'<div class="ws-nav-label">{section}</div>', unsafe_allow_html=True)
        for page in pages:
            st.page_link(page)
    sidebar_status()
navigation.run()
