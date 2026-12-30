# WorkSmart synthetic transaction data dictionary

**Dataset:** `sample_data/synthetic_transactions.csv` (canonical, intentionally dirty teaching fixture). The earlier root-level starter CSV, if present in GitHub history or at the repository root, is not the application fixture.

## Dataset contract

| Property | Value |
|---|---|
| Records | 300, plus one header line |
| Columns | 7, in the order specified below |
| Reporting year | 2026 for this synthetic exercise |
| Encoding / format | UTF-8 CSV, comma delimiter, standards-compliant quoting, CRLF line endings |
| Identifier pattern | `TXN-0001` through `TXN-0300` before defect injection |
| Currency | Ugandan shillings (UGX); intentional anomalous currency cells |
| Source | Procedurally generated fictional data; no real transactions or personal information |
| Generator | `src/synthetic_data.py`, deterministic recipe using seed 2027 |
| SHA-256 | `e8265e1c62b42aa6f1373285a362f153089469849133ef793e57c95350bd3273` |

The reporting year and random-number seed are different concepts. The seed is fixed for reproducibility, not derived from a person's data. Records can occur in any date order; CSV order is by pre-injection ID, not date.

## Field definitions and validation

The CSV has one header row. All input columns should initially be read as strings to preserve whitespace, malformed amounts, mixed date representations, and identifiers. Logical types below describe valid values, not a reason to coerce or silently repair the raw source.

| CSV field (in order) | Meaning and logical type | Required for analysis? | Valid format / allowed values | Review rule |
|---|---|---|---|---|
| `transaction_id` | Fictional transaction identifier, text | Yes | Nonblank, unique (fixture pattern `TXN-0001`) | Flag missing or duplicate identifiers; review both rows rather than auto-delete. Never assume two similar records are duplicates. |
| `transaction_date` | Transaction date, calendar date | Yes | ISO `YYYY-MM-DD`; valid 2026 calendar date in this exercise | Flag blanks, impossible or non-ISO dates, and dates outside the configured exercise period; do not guess ambiguous dates. |
| `transaction_type` | Direction of funds, categorical text | Yes | `income` or `expense` | Review missing or unsupported values (e.g. `refund`); never infer direction solely from an amount. |
| `category` | Transaction grouping, categorical text | Yes | One of the nine canonical category names below | Flag unknown, noncanonical case or padded whitespace; approve changes explicitly. |
| `amount_ugx` | Transaction amount magnitude in whole UGX, integer represented as text | Yes | Positive whole number, no thousand separators, negative signs, or decimals in the canonical fixture. Clean generated values are 25,000–1,500,000 inclusive. | Blank or nonnumeric values are not zero. Negative values may represent reversals; zero and fractional amounts require review. Do not silently round, parse ambiguous input, or invent amounts. The generator’s value range is not a universal business limit. |
| `description` | Short fictional transaction explanation, text | No | Example: `Sample consulting transaction`; optional in the analysis engine | Descriptions are not a source of truth for category or amount; do not infer a correction from an inconsistent description. |
| `currency` | Currency code, categorical text | Yes | Exact uppercase `UGX` for this dataset | Flag missing, case variants and non-UGX values. Never add or compare mixed currencies as UGX without an explicit conversion policy. |

### Canonical categories

The generator assigns income and expense categories as shown below. The current quality engine checks membership of the nine-category vocabulary; it does not yet enforce which category belongs to which transaction type. That distinction is a future validation decision, not an implemented rule.

| Generated income categories | Generated expense categories |
|---|---|
| Sales | Rent |
| Consulting | Transport |
| Training | Utilities |
| | Supplies |
| | Software |
| | Marketing |

## Financial and data-handling semantics

- Income and expense amounts are both positive magnitudes; transaction type determines direction.
- Net movement = eligible income minus eligible expenses. This is exploratory cash movement, not audited profit or loss.
- No currency conversion takes place. All unresolved flagged rows are excluded conservatively, including both rows sharing a duplicate identifier.
- Original input stays immutable. An empty field is unknown, not zero. The generated fixture is purposely dirty and must not be automatically repaired from the synthetic generator. These rules apply to a demonstration, not a complete accounting policy.
- The generator uses only fictional IDs, calendar dates, categories and fixed-pattern descriptions. There are no names, addresses, phone numbers, emails, bank details, client records or credentials. The values have no connection to any real business; never infer productivity or commercial performance from them.

## Reproducibility

From the project root with Python 3.11 or 3.12:

```bash
python -m src.synthetic_data --check
python -m src.synthetic_data --output exports/regenerated_transactions.csv
python -m pytest -q
```

Windows users can substitute `.\.venv\Scripts\python.exe` for `python`; Linux/macOS users can substitute `.venv/bin/python`. The first command verifies the bundled file without writing. The second creates a fresh copy in the ignored `exports/` directory and refuses to overwrite an existing different file. The generator uses only Python's standard library and does not need a network connection or secrets. It reproduces the existing CSV **byte-for-byte**, including original ordering, quotes and line endings. This is a verified matching recipe, not a claim about the undocumented provenance of the initial generator.

Do not edit or re-save the canonical fixture in Excel: that may change raw types, quotes, encoding or line endings and break its checksum. Import a separate copy for exercises.

## Expected quality results

The complete list of 21 changed cells is in [DATA_QUALITY_CASES.md](DATA_QUALITY_CASES.md). One changed duplicate-ID cell also flags the preceding original ID, so there are 22 flagged transaction rows. The current quality engine emits 26 issue entries and excludes those 22 rows:

| Deterministic fixture evidence | Result |
|---|---:|
| Original synthetic rows | 300 |
| Flagged transaction rows | 22 |
| Current quality issue entries | 26 |
| Eligible transaction rows before corrections | 278 |
| Eligible income | UGX 93,240,000 |
| Eligible expenses | UGX 119,989,000 |
| Eligible net movement | UGX -26,749,000 |

Four blank fields receive both a missing-value and a secondary invalid-field issue in the current quality engine. Issue entries are not unique records; subsequent quality-engine hardening may remove redundant entries without changing the 22 flagged rows. These are reproducible acceptance-test figures, **not** real financial results.

See [Issue 2 verification](ISSUE_2_VERIFICATION.md) for evidence and next steps.
