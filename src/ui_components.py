"""WorkSmart visual shell, session preferences and accessible native navigation."""
from html import escape
from pathlib import Path

import streamlit as st

from src.ingestion import default_mapping, map_fields, read_upload
from src.workflow import activate_dataset

ROOT = Path(__file__).resolve().parents[1]

# Validated, static colors only; never interpolate user-controlled HTML or CSS.
PALETTES = {
    "Light": dict(bg="#f2f5f9", surface="#ffffff", alt="#f7f9fc", ink="#172c49",
                  muted="#52647c", border="#dce3ec", primary="#1f62bc", hover="#e9f0fa",
                  income="#147f70", expense="#ae4d38", primary_hover="#174d97",
                  grid="#dce3ec", shadow="0 3px 12px rgba(25,47,78,.075)"),
    "Dark": dict(bg="#111e30", surface="#1a2b41", alt="#223750", ink="#e8eff9",
                 muted="#b6c6dc", border="#39516e", primary="#76b1ff", hover="#2a4565",
                 income="#74d8b5", expense="#ffa791", primary_hover="#4d86cf",
                 grid="#394e69", shadow="0 3px 12px rgba(0,0,0,.2)"),
}
DENSITIES = {"Comfortable": (".78rem", ".95rem"), "Compact": (".52rem", ".72rem")}


def appearance():
    mode = st.session_state.get("ws_theme", "Light")
    return mode if mode in PALETTES else "Light"


def density():
    mode = st.session_state.get("ws_density", "Comfortable")
    return mode if mode in DENSITIES else "Comfortable"


def colors():
    return PALETTES[appearance()]


def apply_design():
    # st.html sends style-only markup to the event container, not a blank
    # Markdown element above the first visible app row.
    palette = colors()
    variables = ";".join(f"--ws-{key.replace('_','-')}:{value}" for key, value in palette.items())
    gap, pad = DENSITIES[density()]
    # Keep primary actions readable in dark mode (accessible white text on blue).
    if appearance() == "Dark":
        variables += ";--ws-action:#245da6;--ws-action-hover:#3475c4"
    else:
        variables += ";--ws-action:#1f62bc;--ws-action-hover:#174d97"
    overrides = (
        f":root{{{variables};--ws-gap:{gap};--ws-card-pad:{pad};color-scheme:{appearance().lower()}}}"
        '[data-testid="stMain"] button[kind="primary"],[data-testid="stMain"] button[data-testid="stBaseButton-primary"],'
        '[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"]{background:var(--ws-action);border-color:var(--ws-action)}'
        '[data-testid="stMain"] button[kind="primary"]:hover,[data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover,'
        '[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--ws-action-hover);color:white}'
    )
    # App-specific theme changes immediately on rerun. Native canvas tables
    # retain Streamlit's own table palette; keep a readable deliberate surface.
    st.html(f"<style>{(ROOT / 'assets' / 'worksmart.css').read_text(encoding='utf-8')}\n{overrides}</style>")


def page_heading(title, description=None):
    with st.container(key="ws_page_heading"):
        st.title(title)
        if description:
            st.caption(description)


def toggle_appearance():
    st.session_state["ws_theme"] = "Dark" if appearance() == "Light" else "Light"


def _set_preferences():
    st.session_state["ws_theme"] = st.session_state["_ws_appearance_choice"]
    st.session_state["ws_density"] = st.session_state["_ws_density_choice"]


def settings_page(access_route=None):
    page_heading("Settings", "Customize the workspace and manage how your session looks.")
    with st.container(border=True, key="ws_appearance_settings"):
        st.subheader("Appearance")
        st.caption("Preferences apply immediately across this workspace session.")
        # Widget keys are ephemeral; canonical preference keys persist across navigation.
        st.session_state["_ws_appearance_choice"] = appearance()
        st.radio("Color theme", list(PALETTES), horizontal=True, key="_ws_appearance_choice", on_change=_set_preferences)
        st.session_state["_ws_density_choice"] = density()
        st.radio("Layout density", list(DENSITIES), horizontal=True, key="_ws_density_choice", on_change=_set_preferences)
        st.caption("Your blue navigation is retained in both color themes. Tables use Streamlit's native high-contrast grid.")
    with st.container(border=True):
        st.subheader("Account & privacy")
        st.write("Manage passwords, trial access and reviews on the Account access page. Your appearance preferences are session-only.")
        if access_route is not None:
            st.page_link(access_route, label="Manage account access", icon=":material/person:")
        st.caption("Uploaded financial data is processed in the current server session. Use fictional data until hosting and security controls are approved.")


def workspace_toolbar(groups, account):
    """Always-visible navigation, current workspace status and theme toggle."""
    with st.container(key="ws_topbar"):
        menu, context, theme = st.columns([2.1, 3, 1.35], vertical_alignment="center")
        with menu:
            with st.popover("Workspace menu", icon=":material/menu:", width="stretch"):
                for section, pages in groups.items():
                    st.caption(section)
                    for page in pages:
                        st.page_link(page)
                if account:
                    from src.ui_access import clear_workspace
                    if st.button("Sign out", key="menu_signout", width="stretch"):
                        clear_workspace()
                        st.rerun()
        with context:
            status = "Administrator" if account and account["role"] == "admin" else "Trial workspace" if account else "Public demo"
            st.html(f'<div class="ws-context"><strong>{status}</strong> · Session only</div>')
        with theme:
            # Button rather than a second theme widget; navigation keeps the preference.
            target = "Dark mode" if appearance() == "Light" else "Light mode"
            icon = ":material/dark_mode:" if appearance() == "Light" else ":material/light_mode:"
            st.button(target, key="ws_theme_toggle", on_click=toggle_appearance, icon=icon, width="stretch")


def load_demo():
    path = ROOT / "sample_data" / "synthetic_transactions.csv"
    raw = path.read_bytes()
    source = read_upload(path.name, raw)
    activate_dataset(st.session_state, map_fields(source, default_mapping(source.columns)), raw=raw, name=path.name)


def sidebar_brand():
    st.html(
        '<div class="ws-brand"><div class="ws-brand-mark">W</div>'
        '<div><div class="ws-brand-name">WorkSmart</div>'
        '<div class="ws-brand-sub">SYNTECHRA</div></div></div>'
    )


def sidebar_navigation(groups):
    """Reserve a real block for every navigation section and its native links.

    Streamlit's Markdown wrapper can have negative bottom margins. Use st.html
    for headings and separate keyed containers rather than compensating with
    z-index or allowing a selected link to cover the preceding label.
    """
    for index, (section, pages) in enumerate(groups.items()):
        with st.container(key=f"ws_nav_group_{index}"):
            st.html(f'<div class="ws-nav-label" role="heading" aria-level="2">{escape(section)}</div>')
            for page in pages:
                st.page_link(page)


def sidebar_status():
    if "df" in st.session_state:
        data = st.session_state.df
        name = escape(str(st.session_state.get("original_name", "Active dataset")))
        message = f'<span class="ws-status-dot"></span><strong>Dataset loaded</strong><br>{len(data):,} records · {name}'
    else:
        message = '<strong>No dataset loaded</strong><br>Upload a file or try the fictional sample.'
    st.html(f'<div class="ws-status">{message}<div class="ws-status-footer">Session-only workspace</div></div>')
