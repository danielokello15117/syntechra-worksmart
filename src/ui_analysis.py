"""Shared Streamlit view selection and deterministic chart presentation."""
from hashlib import sha256
from html import escape
import json

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from src.analytics import analysis_snapshot, chart_data
from src.ui_components import colors, density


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
        with st.expander("Analysis filters", expanded=False):
            with st.form("analysis_filters-" + revision, border=False):
                categories_col, start_col, end_col = st.columns([2, 1, 1])
                with categories_col:
                    categories = st.multiselect("Categories", options, default=current)
                with start_col:
                    start = st.date_input("From date", value=filters["start"])
                with end_col:
                    end = st.date_input("To date", value=filters["end"])
                actions = st.columns(2)
                submitted = actions[0].form_submit_button("Apply filters", type="primary", width="stretch")
                reset = actions[1].form_submit_button("Reset filters", width="stretch")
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


# Stable colors are semantic, while the chart surfaces follow the active theme.
INCOME = "#159985"
EXPENSE = "#d47a55"
INDIGO = "#397ac4"
CATEGORY_COLORS = ["#397ac4", "#159985", "#d47a55", "#8390bd", "#d6a13c", "#9b77cd", "#4d88c8", "#6d8f65"]


def show_metrics(metrics, period):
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
    st.html(
        '<div class="ws-quality-strip">'
        f'<span><strong>{escape(str(period))}</strong> · UGX</span>'
        f'<span><strong>{metrics["source_rows"]:,}</strong> source records</span>'
        f'<span><strong>{metrics["issue_entries"]:,}</strong> issues</span>'
        f'<span><strong>{metrics["excluded_union"]:,}</strong> flagged/excluded</span>'
        f'<span><strong>{metrics["filtered_out"]:,}</strong> outside filters</span></div>'
    )


def chart_style(fig, height=280, *, cartesian=True):
    palette = colors()
    if density() == "Compact":
        height = max(210, height - 35)
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=32, b=14),
        paper_bgcolor=palette["surface"], plot_bgcolor=palette["surface"],
        font=dict(family="Arial, sans-serif", size=11, color=palette["muted"]),
        legend=dict(orientation="h", y=1.04, x=0, xanchor="left", yanchor="bottom"),
        hoverlabel=dict(bgcolor=palette["surface"], font_color=palette["ink"], bordercolor=palette["border"]),
        hovermode="closest",
    )
    if cartesian:
        fig.update_xaxes(showgrid=False, linecolor=palette["grid"], title_font_color=palette["muted"], automargin=True)
        fig.update_yaxes(gridcolor=palette["grid"], zerolinecolor=palette["grid"], title_font_color=palette["muted"], automargin=True)
    return fig


def display_chart(fig):
    # Floating modebar controls covered plotted data on hover. Keep hover
    # values, zoom gestures and reset-by-doubleclick; charts themselves stay
    # confined to their cards and data/report exports are separate actions.
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displaylogo": False, "displayModeBar": False, "responsive": True})


def cash_flow(monthly):
    with st.container(border=True, key="cashflow_card"):
        st.subheader("Cash flow")
        st.caption("Monthly income and expenses · UGX")
        data = monthly.assign(transaction_type=monthly.transaction_type.str.title())
        fig = px.bar(data, x="month", y="amount_ugx", color="transaction_type",
                     barmode="group", color_discrete_map={"Income": INCOME, "Expense": EXPENSE},
                     category_orders={"transaction_type": ["Income", "Expense"]},
                     labels={"amount_ugx": "UGX", "month": "Month", "transaction_type": "Type"})
        fig.update_layout(bargap=.28, legend_title_text="")
        fig.update_traces(hovertemplate="%{x}<br>UGX %{y:,.0f}<extra>%{fullData.name}</extra>")
        fig.update_xaxes(title=None, type="category")
        display_chart(chart_style(fig, height=310))


def spending_mix(expenses):
    with st.container(border=True, key="spending_mix_card"):
        st.subheader("Spending mix")
        st.caption("Share of eligible expenses")
        if not expenses.empty:
            ordered = expenses.sort_values("amount_ugx", ascending=False)
            fig = go.Figure(go.Pie(labels=ordered.category, values=ordered.amount_ugx, hole=.68,
                                   marker=dict(colors=CATEGORY_COLORS, line=dict(color=colors()["surface"], width=2)),
                                   sort=False, textinfo="none",
                                   hovertemplate="%{label}<br>UGX %{value:,.0f}<br>%{percent}<extra></extra>"))
            fig.add_annotation(text="Expenses", x=.5, y=.5, showarrow=False, font=dict(size=13, color=colors()["ink"]))
            chart_style(fig, height=310, cartesian=False)
            fig.update_layout(legend=dict(orientation="h", x=0, y=-.1, font=dict(size=10)), margin=dict(l=8, r=8, t=10, b=35))
            display_chart(fig)
        else:
            st.info("No expense records for these filters.")


def expenses_by_category(expenses):
    with st.container(border=True, key="expense_category_card"):
        st.subheader("Expenses by category")
        st.caption("Ranked by amount · UGX")
        if not expenses.empty:
            fig = px.bar(expenses.sort_values("amount_ugx"), x="amount_ugx", y="category",
                         orientation="h", labels={"amount_ugx": "UGX", "category": "Category"},
                         color_discrete_sequence=[INDIGO])
            fig.update_traces(hovertemplate="%{y}<br>UGX %{x:,.0f}<extra></extra>")
            fig.update_yaxes(title=None)
            display_chart(chart_style(fig, height=max(270, min(760, 30 * len(expenses) + 55))))
        else:
            st.info("No expense records for these filters.")


def transaction_activity(volume):
    with st.container(border=True, key="transaction_activity_card"):
        st.subheader("Transaction activity")
        st.caption("Eligible transactions per month")
        fig = px.area(volume, x="month", y="transactions", markers=True,
                      labels={"transactions": "Records", "month": "Month"},
                      color_discrete_sequence=[INCOME])
        fig.update_traces(fillcolor="rgba(21,153,133,.14)", line=dict(color=INCOME, width=2),
                          hovertemplate="%{x}<br>%{y:,.0f} transactions<extra></extra>")
        fig.update_xaxes(title=None, type="category")
        display_chart(chart_style(fig, height=260))


def show_charts(view):
    """Detailed analytics view retains all four charts."""
    monthly, expenses, volume = chart_data(view)
    if view.empty:
        st.info("No eligible records match the active filters.")
        return
    left, right = st.columns([3, 2])
    with left:
        cash_flow(monthly)
    with right:
        spending_mix(expenses)
    left, right = st.columns([3, 2])
    with left:
        expenses_by_category(expenses)
    with right:
        transaction_activity(volume)


def show_recent_transactions(view):
    """A compact transaction feed, with an accessible native table on demand."""
    with st.container(border=True, key="recent_activity_card"):
        st.subheader("Recent eligible transactions")
        if view.empty:
            st.caption("No transactions match the active filters.")
            return
        recent = view.sort_values("transaction_date", ascending=False, kind="stable").head(8)
        rows = []
        for row in recent.itertuples(index=False):
            amount = float(row.signed_amount)
            css = "ws-positive" if amount >= 0 else "ws-negative"
            arrow = "↙" if amount >= 0 else "↗"
            sign = "+" if amount >= 0 else "−"
            category = escape(str(row.category))
            detail = escape(f"{row.transaction_date.date()} · {row.transaction_id}")
            rows.append(
                '<div class="ws-activity-row" role="listitem">'
                f'<span class="ws-activity-icon" aria-hidden="true">{arrow}</span>'
                f'<div><div class="ws-activity-category">{category}</div><div class="ws-activity-detail">{detail}</div></div>'
                f'<div class="ws-activity-value {css}">{sign}{abs(amount):,.0f}<div class="ws-activity-detail">UGX</div></div>'
                '</div>'
            )
        st.html('<div class="ws-activity-list" role="list" aria-label="Recent eligible transactions">' + "".join(rows) + '</div>')
        with st.expander("View transaction table", expanded=False):
            display = recent[["transaction_date", "transaction_id", "category", "transaction_type", "signed_amount"]].copy()
            display["transaction_type"] = display.transaction_type.str.title()
            st.dataframe(display, hide_index=True, width="stretch",
                         column_config={
                             "transaction_date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
                             "transaction_id": "Reference", "category": "Category", "transaction_type": "Type",
                             "signed_amount": st.column_config.NumberColumn("Net amount (UGX)", format="localized"),
                         })


def show_dashboard_workspace(view):
    """Original dashboard composition: two independent visual lanes."""
    monthly, expenses, volume = chart_data(view)
    if view.empty:
        st.info("No eligible records match the active filters.")
        return
    # The cash-flow panel is the primary content; activity is immediately
    # visible alongside it instead of below four full-size charts.
    with st.container(key="ws_dashboard_grid"):
        main, side = st.columns([1.65, 1])
        with main:
            cash_flow(monthly)
            expenses_by_category(expenses)
        with side:
            show_recent_transactions(view)
            spending_mix(expenses)
        transaction_activity(volume)
