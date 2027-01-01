# SYNTECHRA WorkSmart

**AI-assisted financial reporting, data quality, and productivity measurement.**

> Project status: **v5 enterprise trial preview.** The prior v4.1 Streamlit prototype is deployed at https://syntechra-worksmart.streamlit.app/. This update adds a redesigned responsive workspace and 30-day, metadata-only trial account control plane. Hosted trial activation requires PostgreSQL and live acceptance testing. This is not an independently audited confidential-data service. The sections below document earlier milestone history.

## Problem and goal
Routine spreadsheet reporting often involves repeated cleanup, chart creation, narrative drafting, and manual tracking. WorkSmart aims to help a user upload transactions, inspect quality issues, approve cleaning, analyze results, generate a PDF, and measure actual time saved. Built as a portfolio project and potential training demonstration for SYNTECHRA.

## Planned MVP features
- CSV/XLSX upload (10 MB limit), preview and column mapping.
- Data-quality checks for missing values, invalid dates/amounts, duplicate IDs and inconsistent categories.
- Explicit, non-destructive cleaning review; cleaned data export.
- UGX income, expenses, net movement, monthly trends and category dashboards.
- Manual vs assisted task timing; percentage improvement and negative savings displayed honestly.
- Optional Claude-generated explanations based on aggregated, verified metrics.
- PDF reports, saved analysis metadata, and six-module training walkthrough.

## Stack
Python 3.11+, Streamlit, pandas, openpyxl, Plotly, ReportLab, pypdf, pytest, Anthropic SDK (optional API), and psycopg. The public fictional-data demo needs no credentials; authenticated hosting requires PostgreSQL. SQLite is used only in explicit local tests.

## Repository layout

```text
app.py                   # Streamlit navigation and home
pages/                   # Upload, review, analytics, reports, productivity
src/                     # Data quality, cleaning, analytics, reporting, synthetic generator
tests/                   # Regression and foundation smoke tests
docs/                    # Data dictionary, edge cases and milestone evidence
sample_data/             # Bundled fictional transaction CSV
.streamlit/config.toml   # Local-only app configuration
.github/workflows/       # GitHub Actions test matrix
.env.example             # Blank optional future AI configuration
requirements.txt
GITHUB_ISSUES.md
CODEX_MASTER_PROMPT.md
```

## Quick start

Python 3.11 or 3.12 is recommended. From the repository root (the folder containing `app.py`):

### Windows 11 PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If you have Python 3.11 instead, use `py -3.11 -m venv .venv`. No PowerShell activation or execution-policy change is required.

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run app.py
```

Open **http://127.0.0.1:8501** (or the local URL printed in the terminal), choose **Upload**, and click **Load bundled synthetic sample**. Use the sidebar to review quality issues, clean records, explore the financial data, export PDF reports, and enter observed task durations. Stop the server with Ctrl+C.

For privacy, the default configuration binds to loopback, disables Streamlit usage telemetry, and caps uploads at 10 MB. It is a local single-user prototype, not a secure multi-user host. No Claude key is needed.

See [Issue 1 verification](docs/ISSUE_1_VERIFICATION.md) for recorded tests and limitations.

## Synthetic sample dataset

`sample_data/synthetic_transactions.csv` contains **300 fictional UGX transactions** across 2026, with seven fields for identifiers, dates, transaction directions, categories, amounts, descriptions and currency. The app uses this file (not the earlier root-level Starter Pack CSV).

- The deterministic generator in `src/synthetic_data.py` reproduces the original fixture **byte-for-byte**. The fixture was not replaced or normalized.
- [Data dictionary](docs/DATA_DICTIONARY.md): field definitions, types, allowed values, privacy, amount/currency semantics and reproduction commands.
- [Data quality cases](docs/DATA_QUALITY_CASES.md): exact deliberately injected defects and expected review outcomes.
- [Issue 2 verification](docs/ISSUE_2_VERIFICATION.md): acceptance checklist and test results.

Check or independently regenerate the sample from the repository root:

```bash
python -m src.synthetic_data --check
python -m src.synthetic_data --output exports/regenerated_transactions.csv
```

Use your virtual environment's Python if appropriate. The generator refuses to overwrite a different existing file. 21 deliberate cell changes flag 22 transaction rows; the current engine reports 26 issue entries and uses 278 eligible records for exploratory metrics. These are synthetic test results, not real financial figures.

## MVP workflow
1. Upload file and choose sheet if applicable.
2. Map columns; inspect flagged records.
3. Approve individual corrections; preserve original.
4. Filter dashboard by date/category; verify metrics.
5. Optionally request a Claude narrative from aggregates.
6. Export cleaned file and PDF; log manual and assisted task durations.

## AI and privacy rules
- Python calculates all financial figures. Claude explains metrics; it must not be the calculator of record.
- Send aggregate data only by default. Do not send raw personal or confidential financial records to the API without authorization.
- Keep `ANTHROPIC_API_KEY` in environment variables or Streamlit secrets; never commit `.env` or credentials.
- Show model-generated content as a draft requiring review. Handle API errors and allow reporting without AI.
- For a local single-user MVP, SQLite stores run metadata; define a retention/deletion policy before handling real client data.

## Quality gates
- Valid and corrupt uploads, missing columns, duplicate IDs, invalid dates and amounts.
- Totals reconcile with cleaned, filtered records; no mixed-currency aggregation.
- Zero manual duration produces `N/A`; negative time savings remain negative.
- PDF metrics match the dashboard; AI outage does not block deterministic reports.
- At least three testers complete a synthetic reporting exercise; record real timings and feedback rather than fabricated claims.

## Training guide outline
1. AI-assisted reporting fundamentals and safe data handling.
2. Preparing CSV/Excel files and mapping columns.
3. Reviewing data quality and approving corrections.
4. Reading dashboard metrics and filters.
5. Drafting and verifying Claude summaries.
6. Exporting reports and measuring actual time savings.

Assessment: upload/mapping (15), quality identification (20), cleaning (15), dashboard interpretation (20), AI verification (15), export/tracking (15); suggested pass mark 70/100, with critical calculations correct.

## Build order and issues
See [GITHUB_ISSUES.md](GITHUB_ISSUES.md) for 18 ready-to-transfer issues, dependencies, acceptance criteria and milestones. Prioritize deterministic ingestion/validation/analytics before AI integration.

## Evidence for a portfolio application
When implemented, include commit history, a short screen recording, screenshots, test results, a sample report, anonymized pilot feedback, and a clear statement of your own contributions. **No performance or time-saving claims have been measured yet.**

## License
License not selected. Add a LICENSE file before public reuse or distribution.

## Implemented skeleton (current package)
This repository now includes a **working Streamlit prototype** with upload/preview, read-only quality assessment, conservative KPI preview, and a manually entered productivity calculator. The original MVP features above are the roadmap, not all implemented. The CSV has additional edge cases documented in `docs/DATA_QUALITY_CASES.md`. The sample is at `sample_data/synthetic_transactions.csv`. Run `pip install -r requirements.txt` then `streamlit run app.py` from the repository root. Run tests with `python -m pytest -q`. Claude API, persistence and column mapping are not implemented. Subsequent prototype additions below include cleaning review, chart filters and PDF reporting; those features still need issue-by-issue hardening.

## Cleaning and financial explorer update
New pages: **Review and clean data** and **Interactive financial explorer**. The cleaning page offers opt-in safe normalization proposals, one-cell manual corrections, explicit analysis exclusions, reviewed CSV download and an audit-log download. Original session data remains unchanged. The explorer provides category/date filters, monthly income/expense charts, expense breakdown, transaction volume, and a clearly hypothetical expense-reduction what-if case. Unresolved flagged rows are excluded from all metrics. Run `python -m pytest -q` for edge-case regression tests. These additions are a prototype, not a complete financial accounting system.

## PDF reporting and Codex continuation
A new **Export financial PDF report** page generates a deterministic PDF containing UGX KPIs, monthly figures, top expense categories, data-quality/exclusion notes, and optional user-reviewed narrative. Reports use the full eligible dataset, **not the interactive explorer's current category/date filters**; aligning report filters with the explorer is a tracked next improvement. `CODEX_MASTER_PROMPT.md` provides a unified instruction for Codex to continue improving the existing project. Run `python -m pytest -q` before each major change.

## Version 3: ingestion, dashboard and Claude milestone

The v3 implementation extends v2 in place. Upload UTF-8 CSV or XLSX (10 MB, at
most 50,000 records); select an Excel sheet, explicitly map the seven canonical
fields, and confirm. Six fields are required; description is optional. The
original bytes are retained in session memory for download. Mapping a new
dataset resets stale analysis, corrections, exclusions, filters and narratives.

Data quality checks are conservative. In Review and clean, approve proposals
or make a manual cell correction; excluded rows are not deleted. Download the
reviewed CSV/XLSX and issue/audit logs. Choose Financial dashboard and apply
date/category filters. Those confirmed filters also apply to Financial explorer,
Claude narrative and PDF report. Only eligible UGX records contribute to totals.
Track real observed durations on Productivity tracker; no time savings are
assumed.

### Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py --server.address 127.0.0.1
```

### Optional Claude

The deterministic summary, all charts, cleaning and PDF report work without a
key. For an authorized private deployment, configure the following environment
variables (or root-level Streamlit secrets, never commit them):
```toml
WORKSMART_ENABLE_CLAUDE = "true"
ANTHROPIC_API_KEY = "YOUR_PRIVATE_KEY"
ANTHROPIC_MODEL = "YOUR_AVAILABLE_MODEL_ID"
```
Only allowlisted numeric aggregates and known categories are sent after explicit
consent. The payload is visible before submission; AI claims are reviewed and
must be manually approved before PDF export. API exceptions are sanitized.
No live provider credentials were used in local tests. Do not expose a shared
billable API key on a public demo.

### Live testing and deployment

Community Cloud: https://share.streamlit.io/ — choose the authorized GitHub
repository, branch `main`, main file `app.py`, Python 3.12. No secret is needed
for a synthetic-data demonstration. Use the assigned live URL only once the
deployment is healthy. See [v3 implementation and verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

**Limitations:** This remains a portfolio prototype, not an audited financial
system. Use fictional data on hosted demos. Data and logs are session-local;
SQLite persistence, access controls for private data and real usability testing
are separate backlog work.

## Visual refresh

WorkSmart's dashboard-inspired interface uses a consistent local theme, an
overview on Home, interactive financial charts, a recent-transaction table and
free rule-based insights. All existing data review, filtering, PDF and optional
Claude features are retained. See [UI refresh design notes](docs/UI_REFRESH.md)
for design references and verification instructions.

## v5 enterprise trial preview

The original financial workflow stays intact. The public sample remains available;
trial credentials gate uploads, and a separate admin control plane manages 30-day
accounts, access changes, feature visits and structured feedback without receiving
users' financial files. The trial system requires a durable PostgreSQL connection.

See [Trial deployment and privacy limitations](docs/TRIAL_DEPLOYMENT.md) for
free-tier PostgreSQL configuration, activation and verification. For now, use
fictional data only: server-side Streamlit processing is not zero-knowledge or
independently security audited.
