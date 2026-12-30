# WorkSmart visual refresh

The UI retains the original Streamlit entry point, routes, data quality workflow,
shared filter state, cleaning/audit records, reports and optional Claude integration.
The dashboard and home overview present the same eligible-transaction metrics.
No paid AI or other external APIs, fonts or assets are required for the refreshed UI.

## Visual direction

Modular financial overview cards, a compact navigation sidebar, high-contrast
indigo/teal accents, responsive chart panels, a recent-transaction table and
labelled monetary values. The charts use the exact filtered data, not decorative
sample numbers. No external design assets were copied.

Design references (both Community listings identify these resources as CC BY 4.0):

- Convertica Studio — [Modern Finance Dashboard UI – Smart & Scalable Design](https://www.figma.com/community/file/1522234175468349854/modern-finance-dashboard-ui-smart-scalable-design).
- Aiyegbiroju Segun — [Finance Dashboard UI](https://www.figma.com/community/file/1523990518936021368/finance-dashboard-ui).

The WorkSmart design is an original adaptation of general layout ideas rather
than a pixel-for-pixel recreation. See [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Verification

Run `python -m pytest -q` at the repository root. UI regression tests cover the
home sample loader, KPI reconciliation, chart rendering, recent-record ordering,
and empty filter selections with no API key.

Manual browser checks: at desktop and mobile widths, open Home, load the bundled
sample, navigate to Financial dashboard, confirm metrics and charts, apply/reset
filters, visit the remaining pages, and generate a PDF. Public hosting should
keep Claude disabled unless access and costs are explicitly controlled.
