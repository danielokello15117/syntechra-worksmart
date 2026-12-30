"""Shared Streamlit view selection and deterministic chart presentation."""
from hashlib import sha256
import json

import streamlit as st
import plotly.express as px
from src.analytics import analysis_snapshot, chart_data


def active_analysis(*, controls=False):
    if "df" not in st.session_state:
        st.info("Load a dataset on the Upload page first.")
        st.stop()
    state = st.session_state
    df = state.get("working", state.df)
    options = sorted(df["category"].dropna().astype(str).unique()) if "category" in df else []
    # Retain the confirmed selection across pages; explicitly reset on dataset load.
    filters = state.get("filters", {"categories": None, "start": None, "end": None})
    if controls:
        revision = f'{state.get("revision",0)}-{state.get("review_revision",0)}'
        current = options if filters["categories"] is None else [c for c in filters["categories"] if c in options]
        with st.form("analysis_filters-" + revision):
            categories = st.multiselect("Categories", options, default=current)
            left, right = st.columns(2)
            with left:
                start = st.date_input("From date", value=filters["start"])
            with right:
                end = st.date_input("To date", value=filters["end"])
            submitted = st.form_submit_button("Apply filters", type="primary")
        if submitted:
            if start and end and start > end:
                st.error("The start date must not exceed the end date. Existing filters are unchanged.")
            else:
                filters = {"categories": categories, "start": start, "end": end}
                state["filters"] = filters
        if st.button("Reset filters"):
            state["filters"] = {"categories": None, "start": None, "end": None}
            # Refresh form widgets as well as the shared filters.
            state["review_revision"] = state.get("review_revision", 0) + 1
            st.rerun()
    start, end = filters["start"], filters["end"]
    view, metrics = analysis_snapshot(df, state.get("excluded", []), expected_year=state.get("expected_year", 2026), **filters)
    date_text = f"{start or 'First eligible date'} to {end or 'Last eligible date'}"
    if not view.empty:
        date_text = f"{view.transaction_date.min().date()} to {view.transaction_date.max().date()}"
    # Bind narrative/PDF to the actual dataset, filters and reviewed rows.
    signature = sha256((str(state.get("source_hash", "")) + str(state.get("review_revision", 0)) + json.dumps(filters, default=str, sort_keys=True) + view.to_csv(index=False)).encode()).hexdigest()
    return view, metrics, date_text, signature


def show_metrics(metrics, period):
    st.caption(f"Eligible period: {period} • UGX only; no currency conversion.")
    a,b,c,d = st.columns(4)
    a.metric("Income (UGX)", f'{metrics["income"]:,.0f}')
    b.metric("Expenses (UGX)", f'{metrics["expenses"]:,.0f}')
    c.metric("Net movement (UGX)", f'{metrics["net"]:,.0f}')
    d.metric("Included records", metrics["count"])
    st.info(f'{metrics["issue_entries"]} unresolved issues · {metrics["excluded_union"]} flagged or excluded rows · {metrics["filtered_out"]} eligible rows outside filters · {metrics["source_rows"]} source records')


def show_charts(view):
    monthly, expenses, volume = chart_data(view)
    if view.empty:
        st.info("No eligible records match the active filters.")
        return
    st.plotly_chart(px.bar(monthly, x="month", y="amount_ugx", color="transaction_type", barmode="group", title="Monthly income and expenses", color_discrete_map={"income":"#159B80","expense":"#D26959"}, labels={"amount_ugx":"UGX","month":"Month","transaction_type":"Type"}), use_container_width=True)
    left,right=st.columns(2)
    with left:
        if not expenses.empty:
            st.plotly_chart(px.bar(expenses.sort_values("amount_ugx"),x="amount_ugx",y="category",orientation="h",title="Expenses by category",labels={"amount_ugx":"UGX","category":"Category"},color_discrete_sequence=["#087F83"]),use_container_width=True)
        else: st.info("No expense records for these filters.")
    with right:
        st.plotly_chart(px.line(volume,x="month",y="transactions",markers=True,title="Monthly transaction volume",labels={"transactions":"Transactions","month":"Month"},color_discrete_sequence=["#087F83"]),use_container_width=True)
