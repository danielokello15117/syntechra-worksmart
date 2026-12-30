# Issue 2 — Create synthetic data and data dictionary

Verification date: 2026-12-30. Scope: deterministic fictional data and documentation.

## Acceptance evidence

| Requirement | Evidence |
|---|---|
| CSV has 300 rows | 300 transaction records plus one header, verified using the standard CSV parser |
| Reproducible fixture | Standard-library generator reproduces the original CSV byte-for-byte using seed 2027; SHA-256 matches the original |
| Missing dates | Line 13 is blank; lines 27 and 242 intentionally contain impossible dates |
| Invalid amounts | Negative, zero, nonnumeric, missing, fractional and comma-formatted amounts remain at their documented lines |
| Duplicate IDs | Lines 121–122 share `TXN-0120`; both are flagged without deletion |
| Inconsistent categories | Unknown, padded/lowercase and uppercase categories, plus an uncategorized value, remain present |
| No real personal data | Generator uses only sequential fictional identifiers, calendar dates, fixed category names, amounts, constant synthetic descriptions and currency codes; no external inputs or API calls |
| Expected test cases documented | `docs/DATA_DICTIONARY.md` and `docs/DATA_QUALITY_CASES.md` describe the fields, all intentional mutations, expected review behavior, eligible and flagged rows, and metric totals |

## Preservation and reproducibility

The supplied fixture at `sample_data/synthetic_transactions.csv` is unchanged.
The matching deterministic recipe was reconstructed and verified exhaustively
rather than assuming an undocumented original generation process.

SHA-256: `e8265e1c62b42aa6f1373285a362f153089469849133ef793e57c95350bd3273`

The generator refuses to overwrite a different existing file. This protects
the original fixture and any unrelated input files. The generated sample
includes 21 intentional cell mutations and 22 flagged rows (both duplicate
IDs are flagged). The current quality engine reports 26 issue entries and
278 eligible records. It emits two issues for four blank fields, a known
quality-engine limitation to address in the later quality-engine issue.

## Regression and verification

- Issue #1 baseline: **24 passed**.
- Issue #2 updated suite (Python 3.12): **34 passed**, including ten new
  deterministic-data, schema, defect, privacy-by-construction, conservative
  metric and non-overwrite/CLI verification cases.
- Original fixture checksum verified with `python -m src.synthetic_data --check`.
- Existing upload sample, quality, cleaning, analytics, PDF and foundation
  tests remain unchanged and pass.
- GitHub Actions for Issue #1 passed on Python 3.11 and 3.12. The existing
  workflow will also run the expanded Issue #2 suite after publication; its
  Issue #2 remote result has not been run/verified yet.

## Run locally

From the project root:

```bash
python -m src.synthetic_data --check
python -m src.synthetic_data --output exports/regenerated_transactions.csv
python -m pytest -q
```

No real transaction data, external services or credentials are used. This
is a teaching and regression fixture, not commercial accounting data.

## Folder-safe publication

Publish the Issue 2 changes to GitHub, preserving paths. The supplied canonical
CSV does not need re-uploading. The relevant paths are:

- `src/synthetic_data.py`
- `tests/test_synthetic_data.py`
- `docs/DATA_DICTIONARY.md`
- `docs/DATA_QUALITY_CASES.md`
- `docs/ISSUE_2_VERIFICATION.md`
- `docs/ISSUE_1_VERIFICATION.md` (publication follow-up)
- `README.md`
- `GITHUB_ISSUES.md`

Suggested commit: `Implement Issue 2 deterministic synthetic dataset and data dictionary`.

Issue #2 is implemented and verified locally; keep the GitHub issue open
until these files are actually published and the updated CI run passes.
Issue #3 (upload validation and preview) follows. Input data processing,
column mapping, quality-engine refinements, Claude and persistence remain
separate issues.
