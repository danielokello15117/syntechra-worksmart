"""Shared Streamlit view selection and deterministic chart presentation."""
from hashlib import sha256
import json

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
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
        with st.expander("Analysis filters", expanded=True):
            with st.form("analysis_filters-" + revision, border=False):
                categories_col, start_col, end_col = st.columns([2, 1, 1])
                with categories_col:
                    categories = st.multiselect("Categories", options, default=current)
                with start_col:
                    start = st.date_input("From date", value=filters["start"])
                with end_col:
                    end = st.date_input("To date", value=filters["end"])
                submitted = st.form_submit_button("Apply filters", type="primary")
            reset = st.button("Reset filters")
        if submitted:
            if start and end and start > end:
                st.error("The start date must not exceed the end date. Existing filters are unchanged.")
            else:
                filters = {"categories": categories, "start": start, "end": end}
                state["filters"] = filters
        if reset:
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


# A consistent chart vocabulary across dashboard and explorer.
INCOME = "#13867B"
EXPENSE = "#C96B4D"
INDIGO = "#6152CF"
INK = "#243450"
MUTED = "#566780"
GRID = "#E7EBF2"
CATEGORY_COLORS = ["#6152CF", "#15968A", "#C96B4D", "#8390BD", "#D6A13C", "#9B77CD", "#4D88C8", "#6D8F65"]


def show_metrics(metrics, period):
    st.caption(f"Eligible period: {period} • UGX only; no currency conversion.")
    values = [
        ("income_metric", "Income (UGX)", f'{metrics["income"]:,.0f}'),
        ("expense_metric", "Expenses (UGX)", f'{metrics["expenses"]:,.0f}'),
        ("net_metric", "Net movement (UGX)", f'{metrics["net"]:,.0f}'),
        ("records_metric", "Included records", metrics["count"]),
    ]
    with st.container(key="overview_metrics"):
        columns = st.columns(4)
        for col, (key, label, value) in zip(columns, values):
            with col, st.container(key=key):
                st.metric(label, value)
    st.caption(
        f'{metrics["issue_entries"]} unresolved issues · {metrics["excluded_union"]} flagged or excluded rows · '
        f'{metrics["filtered_out"]} eligible rows outside filters · {metrics["source_rows"]} source records'
    )


def chart_style(fig, height=280, *, cartesian=True):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=10, b=10),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Arial, sans-serif", size=12, color=MUTED),
        legend=dict(orientation="h", y=1.08, x=0, xanchor="left", yanchor="bottom"),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color=INK),
    )
    if cartesian:
        fig.update_xaxes(showgrid=False, linecolor=GRID, title_font_color=MUTED, automargin=True)
        fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, title_font_color=MUTED, automargin=True)
    return fig


def display_chart(fig):
    st.plotly_chart(fig, use_container_width=True, theme=None, config={"displaylogo": False, "responsive": True})


def show_charts(view):
    monthly, expenses, volume = chart_data(view)
    if view.empty:
        st.info("No eligible records match the active filters.")
        return
    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        st.subheader("Cash flow")
        st.caption("Monthly income and expenses · UGX")
        data = monthly.assign(transaction_type=monthly.transaction_type.str.title())
        fig = px.bar(data, x="month", y="amount_ugx", color="transaction_type",
                     barmode="group", color_discrete_map={"Income": INCOME, "Expense": EXPENSE},
                     category_orders={"transaction_type": ["Income", "Expense"]},
                     labels={"amount_ugx": "UGX", "month": "Month", "transaction_type": "Type"})
        fig.update_layout(bargap=.25, legend_title_text="")
        fig.update_traces(hovertemplate="%{x}<br>UGX %{y:,.0f}<extra>%{fullData.name}</extra>")
        fig.update_xaxes(title=None, type="category")
        display_chart(chart_style(fig, height=300))
    with right, st.container(border=True):
        st.subheader("Spending mix")
        st.caption("Share of filtered expenses")
        if not expenses.empty:
            ordered = expenses.sort_values("amount_ugx", ascending=False)
            fig = go.Figure(go.Pie(labels=ordered.category, values=ordered.amount_ugx, hole=.67,
                                   marker=dict(colors=CATEGORY_COLORS, line=dict(color="#fff", width=2)),
                                   sort=False, textinfo="none",
                                   hovertemplate="%{label}<br>UGX %{value:,.0f}<br>%{percent}<extra></extra>"))
            fig.add_annotation(text="Expenses", x=.5, y=.5, showarrow=False, font=dict(size=13, color=INK))
            chart_style(fig, height=300, cartesian=False)
            fig.update_layout(legend=dict(orientation="h", x=0, y=-.08, font=dict(size=10)))
            display_chart(fig)
        else:
            st.info("No expense records for these filters.")
    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        st.subheader("Expenses by category")
        if not expenses.empty:
            fig = px.bar(expenses.sort_values("amount_ugx"), x="amount_ugx", y="category",
                         orientation="h", labels={"amount_ugx": "UGX", "category": "Category"},
                         color_discrete_sequence=[INDIGO])
            fig.update_traces(hovertemplate="%{y}<br>UGX %{x:,.0f}<extra></extra>")
            fig.update_yaxes(title=None)
            display_chart(chart_style(fig, height=max(260, min(760, 30 * len(expenses) + 55))))
        else:
            st.info("No expense records for these filters.")
    with right, st.container(border=True):
        st.subheader("Transaction activity")
        st.caption("Eligible transactions per month")
        fig = px.area(volume, x="month", y="transactions", markers=True,
                      labels={"transactions": "Records", "month": "Month"},
                      color_discrete_sequence=[INCOME])
        fig.update_traces(fillcolor="rgba(19,134,123,.13)", line=dict(color=INCOME, width=2),
                          hovertemplate="%{x}<br>%{y:,.0f} transactions<extra></extra>")
        fig.update_xaxes(title=None, type="category")
        display_chart(chart_style(fig, height=280))


def show_recent_transactions(view):
    with st.container(border=True):
        st.subheader("Recent eligible transactions")
        if view.empty:
            st.caption("No transactions match the active filters.")
            return
        recent = view.sort_values("transaction_date", ascending=False, kind="stable").head(8)
        display = recent[["transaction_date", "transaction_id", "category", "transaction_type", "signed_amount"]].copy()
        display["transaction_type"] = display.transaction_type.str.title()
        st.dataframe(display, hide_index=True, use_container_width=True,
                     column_config={
                         "transaction_date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
                         "transaction_id": "Reference",
                         "category": "Category",
                         "transaction_type": "Type",
                         "signed_amount": st.column_config.NumberColumn("Net amount (UGX)", format="localized"),
                     })
        st.caption("Latest 8 records, or fewer if the active selection is smaller. Negative amounts are expenses.")
