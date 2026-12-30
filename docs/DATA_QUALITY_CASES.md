# Synthetic dataset: deliberate edge cases

All 300 records in `sample_data/synthetic_transactions.csv` are fictional.
The file is intentionally dirty. CSV line numbers include the header (line 1);
data records run from line 2 through line 301. The generator reproduces the
supplied fixture without overwriting or repairing it. See the
[data dictionary](DATA_DICTIONARY.md) for data semantics and regeneration.

| CSV line | Field | Exact raw value / scenario | Expected behavior |
|---|---|---|---|
| 13 | transaction_date | Empty | Flag missing date |
| 16 | amount_ugx | `-45000` | Flag unexpected sign; possible reversal needs review |
| 27 | transaction_date | `2026-02-30` | Flag impossible date |
| 32 | amount_ugx | `0` | Flag for review |
| 41 | amount_ugx | `not_available` | Flag nonnumeric |
| 45 | currency | `USD` | Flag currency mismatch; never aggregate without conversion |
| 59 | amount_ugx | Empty | Flag missing; never assume zero |
| 63 | category | `Transprt` | Flag unknown category |
| 78 | category | ` transport ` (padding) | Flag inconsistent whitespace/case |
| 84 | transaction_id | Two spaces | Flag missing identifier |
| 97 | category | `SOFTWARE` | Flag inconsistent case |
| 108 | transaction_date | `2027-01-03` | Flag outside expected period |
| 121 and 122 | transaction_id | `TXN-0120` on both lines (line 122 changed) | Flag both; review, do not auto-delete |
| 143 | amount_ugx | `15000.75` | Flag fractional UGX; review rounding policy |
| 177 | transaction_type | Empty | Flag missing |
| 189 | transaction_type | `refund` | Flag unsupported type; decide treatment |
| 203 | currency | Empty | Flag missing |
| 219 | category | `Other / Uncategorized` | Flag for mapping |
| 242 | transaction_date | `31/11/2026` | Flag invalid/non-ISO |
| 261 | amount_ugx | `1,250,000` (quoted CSV field) | Flag nonnumeric until parsing policy approved |
| 286 | currency | `ugx` | Flag currency normalization |

## Expected counts

21 cells are intentionally changed in 21 rows; the duplicate ID additionally
flags the unmodified row 121. The current quality engine therefore flags
22 unique rows, with 26 issue entries due to secondary errors for four blank
fields (date, amount, type and currency). It omits all 22 flagged rows from
its eligible dataset; 278 records remain.

The deliberately corrupted category does not rewrite the original synthetic
description. A description is not proof that a category should be repaired.

## Scope limits

These are test cases for the existing 2026 fixture. The current conservative
quality engine flags the cases above, including fractional amounts.
Do not treat the generator's pre-injection values as solutions to real-world
missing data or use the sample for audited financial reporting. More robust
ingestion, field mapping, quality handling and opt-in corrections remain
separate backlog issues.
