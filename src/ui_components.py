"""Presentation-only elements and shared demo entry point."""
from html import escape
from pathlib import Path

import streamlit as st

from src.ingestion import default_mapping, map_fields, read_upload
from src.workflow import activate_dataset

ROOT = Path(__file__).resolve().parents[1]


def apply_design():
    st.markdown(f"<style>{(ROOT / 'assets' / 'worksmart.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def page_heading(title, description=None):
    st.title(title)
    if description:
        st.caption(description)


def load_demo():
    path = ROOT / "sample_data" / "synthetic_transactions.csv"
    raw = path.read_bytes()
    source = read_upload(path.name, raw)
    activate_dataset(st.session_state, map_fields(source, default_mapping(source.columns)), raw=raw, name=path.name)


def sidebar_brand():
    st.markdown(
        '<div class="ws-brand"><div class="ws-brand-mark">W</div>'
        '<div><div class="ws-brand-name">WorkSmart</div>'
        '<div class="ws-brand-sub">SYNTECHRA</div></div></div>',
        unsafe_allow_html=True,
    )


def sidebar_status():
    if "df" in st.session_state:
        data = st.session_state.df
        name = escape(str(st.session_state.get("original_name", "Active dataset")))
        message = f'<span class="ws-status-dot"></span><strong>Dataset loaded</strong><br>{len(data):,} records · {name}'
    else:
        message = '<strong>No dataset loaded</strong><br>Upload a file or try the fictional sample.'
    st.markdown(f'<div class="ws-status">{message}</div>', unsafe_allow_html=True)
    st.caption("Session workspace · No financial records stored in the account database.")
