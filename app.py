"""SYNTECHRA WorkSmart local-first application entry point."""

import streamlit as st

st.set_page_config(
    page_title="SYNTECHRA WorkSmart",
    page_icon="📊",
    layout="wide",
)


def home() -> None:
    st.title("SYNTECHRA WorkSmart")
    st.caption("Financial data quality, reporting and productivity measurement")
    st.markdown(
        "Inspect and review transaction data, explore financial activity, and "
        "prepare a report using the local Streamlit prototype."
    )
    st.subheader("Start with your data")
    st.page_link("pages/1_Upload.py", label="Upload transactions or load the synthetic sample")
    st.markdown(
        "- Review flagged records and explicitly approve corrections.\n"
        "- Explore eligible transactions and export an exploratory PDF.\n"
        "- Record observed manual and assisted task durations."
    )
    st.info(
        "No API key is required for ingestion, cleaning, dashboarding or PDF export. "
        "Claude narratives are optional and require explicitly configured credentials and consent."
    )
    st.warning(
        "For hosted testing, use synthetic data only. Prototype only. Calculations exclude flagged records and are not suitable "
        "for audited financial reporting. Use synthetic data while evaluating the app."
    )


# Explicit order avoids duplicate numbering in the original page filenames and
# preserves all existing page implementations and URLs.
navigation = st.navigation(
    {
        "WorkSmart": [st.Page(home, title="Home", icon="🏠", default=True)],
        "Data review": [
            st.Page("pages/1_Upload.py", title="Upload", url_path="Upload"),
            st.Page("pages/2_Data_Quality.py", title="Data quality", url_path="Data_Quality"),
            st.Page("pages/3_Cleaning.py", title="Review and clean", url_path="Cleaning"),
        ],
        "Analysis & reporting": [
            st.Page("pages/3_Dashboard.py", title="Financial dashboard", url_path="Dashboard"),
            st.Page("pages/4_Financial_Explorer.py", title="Financial explorer", url_path="Financial_Explorer"),
            st.Page("pages/5_Claude_Narrative.py", title="Claude narrative", url_path="Claude_Narrative"),
            st.Page("pages/5_PDF_Report.py", title="PDF report", url_path="PDF_Report"),
            st.Page("pages/4_Productivity.py", title="Productivity tracker", url_path="Productivity"),
        ],
    }
)
navigation.run()
