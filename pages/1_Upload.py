from hashlib import sha256
import streamlit as st
from src.ingestion import IngestionError, read_upload, sheet_names, default_mapping, map_fields, FIELDS
from src.quality import REQUIRED
from src.workflow import activate_dataset
from src.ui_access import private_upload_allowed
from src.ui_components import load_demo, page_heading

page_heading("Upload & map transactions", "CSV or XLSX • 10 MB maximum • 50,000 records • Original bytes remain unchanged.")
st.info("The public demo uses fictional data. Authorized trial users can test uploads in a session-only workspace. Do not use confidential data without organizational approval of the server-side processing environment.")
if st.button("Load bundled synthetic sample", type="primary"):
    load_demo()
    st.success("Loaded 300 fictional transactions.")
upload = None
if private_upload_allowed():
    upload = st.file_uploader("Choose a transaction file", type=["csv", "xlsx"])
else:
    st.caption("Sign in to an active trial account to upload a file. The sample remains available.")
if upload is not None:
    try:
        raw = upload.getvalue()
        fingerprint = sha256(raw).hexdigest()[:16]
        sheets = sheet_names(upload.name, raw)
        sheet = st.selectbox("Worksheet", sheets, key=f"sheet-{fingerprint}") if sheets else None
        source = read_upload(upload.name, raw, sheet)
        st.subheader("Source preview")
        st.dataframe(source.head(30), use_container_width=True)
        st.subheader("Map transaction fields")
        st.caption("Review the suggested mapping. Description is optional; the other six fields are required.")
        suggested = default_mapping(source.columns)
        options = [None, *source.columns]
        with st.form(f"mapping-{fingerprint}-{sheet}"):
            columns = st.columns(2)
            mapping = {}
            for index, field in enumerate(FIELDS):
                with columns[index % 2]:
                    mapping[field] = st.selectbox(field + (" *" if field in REQUIRED else ""), options,
                        index=options.index(suggested[field]), format_func=lambda x: "— Not mapped —" if x is None else str(x))
            year_check = st.checkbox("Restrict transactions to a reporting year", value=False)
            year = st.number_input("Reporting year (if enabled)", 1900, 2200, 2026, step=1)
            submit = st.form_submit_button("Confirm mapping and load dataset", type="primary")
        if submit and private_upload_allowed():
            frame = map_fields(source, mapping)
            activate_dataset(st.session_state, frame, raw=raw, name=upload.name, expected_year=int(year) if year_check else None)
            st.success(f"Loaded {len(frame):,} mapped records. Previous analysis state was cleared.")
    except IngestionError as exc:
        st.error(str(exc))
if "df" in st.session_state:
    st.subheader("Active dataset")
    st.caption(f"{st.session_state.original_name} • {len(st.session_state.df):,} records • Source checksum: {st.session_state.source_hash[:12]}…")
    st.dataframe(st.session_state.df.head(30), use_container_width=True)
    st.download_button("Download unchanged original", st.session_state.original_bytes, file_name=st.session_state.original_name)
    st.caption("Continue using Data quality in the sidebar.")
