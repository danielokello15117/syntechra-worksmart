# WorkSmart v3 — Ingestion, analytics and optional Claude

Build on public tag v2; preserve the original synthetic dataset and existing application entry point. A public portfolio demo is not a production financial system.

## Implementation / evidence
| Scope | Implementation | Automated evidence |
|---|---|---|
| #3 File ingestion | Bounded UTF-8 CSV and XLSX, 10 MB, 50,000 rows, 100 columns, bounded ZIP expansion, worksheet selection, corrupt-file rejection | `test_bad_uploads`, `test_excel_sheet_and_formula_safe_export` |
| #4 Mapping | Explicit confirmation, seven canonical fields, six required, optional description, duplicate-source mapping rejected | `test_mapping_and_alternate_headers` |
| #5 Quality | Original fixture contract retained; strict ISO dates, optional reporting year for uploads, finite integer UGX, case/type review | `test_strict_types_currency_date_and_year_policy`, existing fixture tests |
| #6–7 Cleaning/export | Original bytes preserved, explicit per-cell corrections, stale checks, non-destructive exclusions and logs, CSV and non-formula XLSX | Existing cleaning tests, `test_new_dataset_resets_all_analysis_state_and_preserves_original`, Excel export test |
| #8–9 Dashboard | Shared category/date filters, deterministic totals and issue/exclusion counts, three Plotly charts, hypothetical scenario | `test_chart_pdf_and_filter_reconciliation`, `test_interactive_filters_and_pdf` |
| #10 Time tracking | User-confirmed observed task name/date/durations/notes; positive or negative differences, zero handling, session log export | `test_productivity` |
| #11–12 Claude | Explicit feature flag and secret/model configuration; aggregate payload only, preview and consent, sanitized errors, conservative claim flags and user review; no AI overwrites metrics | `test_aggregate_only_claude_and_opt_in`, `test_claude_error_is_safe` |
| #13 PDF | Same confirmed filters as dashboard; issue counts, exclusions, optional approved narrative, stale output invalidation | Existing reporting tests, PDF reconciliation |

The 300-row fixture SHA-256 remains `e8265e1c62b42aa6f1373285a362f153089469849133ef793e57c95350bd3273`. Without corrections or filters: 26 issue entries, 22 flagged rows, 278 eligible, income UGX 93,240,000, expenses UGX 119,989,000, net UGX -26,749,000.

## Deployment and limitations

- Browser demo: only synthetic or explicitly non-sensitive data; upload is processed server-side, session state is not persistent. The user must not treat the demo as a private data store.
- Claude is disabled by default. A real API request requires an authorized Anthropic API key and available model ID. Mocked regression tests are not actual provider-response verification. Never enable a shared billable key on unrestricted public access.
- An optional reporting-year check applies only when selected for uploaded files. The supplied sample uses 2026. Mixed currency entries are flagged and excluded, never converted. Data quality checks are intentionally conservative.
- No user accounts, durable storage or persistent audit log; SQLite and multi-user pilot are later backlog items. Text review is heuristic, not independent verification or advice.
- CSV exports preserve text; opening CSV in a spreadsheet may interpret formulas. Prefer the XLSX reviewed export where cell content is explicitly written as text.
- Run `python -m pytest -q` to reproduce the complete local automated suite. See GitHub Actions for remote results when published.

## Streamlit Community Cloud
1. Publish this code to the authorized GitHub repository.
2. Sign into https://share.streamlit.io/ and connect GitHub if necessary.
3. Select repository `danielokello15117/syntechra-worksmart`, branch `main`, entrypoint `app.py`, Python 3.12 and an available app URL.
4. Deploy with no Anthropic secret for public testing. Use an access-restricted deployment for actual AI activation; then set server secrets `WORKSMART_ENABLE_CLAUDE="true"`, `ANTHROPIC_API_KEY`, and `ANTHROPIC_MODEL` using the hosting secret settings.
5. Open the assigned `streamlit.app` link, load the bundled sample, visit Data quality, Review and clean, Financial dashboard, Financial explorer, Claude narrative and PDF report. Test the download.
