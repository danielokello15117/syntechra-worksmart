# SYNTECHRA WorkSmart

**AI-assisted financial reporting, data quality, and productivity measurement.**

> Project status: **MVP specification and synthetic sample data provided. The application has not yet been implemented.** Do not interpret the screenshots, outcomes, or capabilities below as a deployed product.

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
Python 3.11+, Streamlit, pandas, openpyxl, Plotly, SQLite, Anthropic Python SDK, ReportLab, pytest. **These are planned dependencies, not yet installed by this repository.**

## Repository layout (target)
```text
app.py
requirements.txt
.env.example
src/{ingestion,validation,cleaning,analytics,ai_assistant,reporting,productivity,database}.py
pages/{1_Upload,2_Data_Quality,3_Dashboard,4_AI_Insights,5_Reports,6_Productivity}.py
tests/
sample_data/
docs/
```

## Quick start (after implementation)
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
This package contains **planning artifacts and a dataset only**. The above commands will work after the application and requirements file are implemented.

## Synthetic sample dataset
`synthetic_transactions.csv` contains **300 fictional UGX transactions** across 2026. Columns: `transaction_id`, `transaction_date` (ISO date when valid), `transaction_type` (`income`/`expense`), `category`, `amount_ugx` (non-negative magnitude), `description`, `currency` (`UGX`). The sample includes intentional problems for validation testing:

| CSV data row (excluding header) | Deliberate issue |
|---|---|
| 12 | Missing date |
| 26 | Invalid date `2026-02-30` |
| 40 | Nonnumeric amount |
| 58 | Missing amount |
| 77 | Category padded and lowercased |
| 96 | Category uppercased |
| 121 | Duplicate transaction ID (same as row 120) |
| 176 | Missing transaction type |
| 202 | Missing currency |
| 241 | Invalid date `31/11/2026` |

**Data semantics:** `amount_ugx` is a positive magnitude; `transaction_type` determines income versus expense. Net movement = sum(income) minus sum(expense). Invalid rows must be flagged and excluded from metrics until resolved; never silently treat missing amounts as zero. Duplicate ID is a warning requiring review, not automatic deletion. Dates use 2026 as the reporting year. All data is synthetic and not representative of an actual business.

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
