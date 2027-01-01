"""SYNTECHRA WorkSmart local-first application entry point."""

import streamlit as st

from src.ui_analysis import active_analysis, show_charts, show_metrics, show_recent_transactions
from src.ui_access import (access_page, account_context, admin_page, clear_workspace,
                           heartbeat, record_visit, private_upload_allowed, date_text)
from src.ui_components import apply_design, load_demo, page_heading, sidebar_brand, sidebar_status

st.set_page_config(
    page_title="SYNTECHRA WorkSmart",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="auto",
)


def home() -> None:
    page_heading("SYNTECHRA WorkSmart", "Financial overview · Review, analyse and report transaction data.")
    if "df" in st.session_state:
        st.markdown('<div class="ws-hero ws-hero-compact"><div class="ws-eyebrow">Financial workspace</div><h2>Financial overview</h2></div>', unsafe_allow_html=True)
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
                if private_upload_allowed():
                    st.write("Map CSV or XLSX fields and review issues before analysis.")
                    st.page_link("pages/1_Upload.py", label="Upload transactions", icon=":material/upload_file:")
                else:
                    st.write("A trial account is required to upload your own file.")
                    st.page_link(access_route, label="Trial account access", icon=":material/lock:")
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
    st.caption("Financial calculations exclude flagged records and are not suitable for audited financial reporting. Do not upload confidential records until your organization has approved the hosting and security controls.")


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
# Access checks occur before the protected navigation is registered.
store, account = account_context()
access_route = st.Page(access_page, title="Account access", icon=":material/person:", url_path="Access")
if account and account["must_change"]:
    # Retain /Access while the role changes so the login form does not navigate
    # to an unregistered URL. The default fallback is also a password gate.
    groups = {"Account": [
        st.Page(access_page, title="Change password", icon=":material/lock:", default=True),
        access_route]}
elif account and account["role"] == "admin":
    groups = {"Administration": [
        st.Page(admin_page, title="Access management", icon=":material/admin_panel_settings:", default=True),
        access_route]}
else:
    groups["Account"] = [access_route]

navigation = st.navigation(groups, position="hidden")
apply_design()
with st.sidebar:
    sidebar_brand()
    for section, pages in groups.items():
        st.markdown(f'<div class="ws-nav-label">{section}</div>', unsafe_allow_html=True)
        for page in pages:
            st.page_link(page)
    if not account or account["role"] != "admin":
        sidebar_status()
    if account:
        st.caption(account["username"] + (" · Administrator" if account["role"] == "admin" else " · Trial"))
        if account["expires_at"]:
            st.caption("Expires " + date_text(account["expires_at"]))
        if st.button("Sign out", key="sidebar_signout", use_container_width=True):
            clear_workspace()
            st.rerun()

# The compact menu remains visible independently of native sidebar collapse.
# It uses Streamlit page links; no fragile injected JavaScript or hidden arrow dependency.
with st.container(key="ws_quicknav"):
    with st.popover("Workspace menu", icon=":material/menu:", use_container_width=True):
        for section, pages in groups.items():
            st.caption(section)
            for page in pages:
                st.page_link(page)
        if account and st.button("Sign out", key="menu_signout", use_container_width=True):
            clear_workspace()
            st.rerun()

if notice := st.session_state.pop("ws_access_notice", None):
    st.warning(notice)
if account:
    heartbeat()
    record_visit(store, account, navigation.url_path or "home")
navigation.run()
