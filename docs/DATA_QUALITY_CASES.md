# Synthetic dataset: deliberate edge cases

All 300 records are fictional. CSV line numbers below include the header (line 1). The source file is intentionally dirty. Do not automatically repair ambiguous records.

| CSV line | Scenario | Expected behavior |
|---|---|---|
| 13 | Blank date | Flag missing date |
| 16 | Negative amount | Flag unexpected sign; possible reversal requires review |
| 27 | Impossible date `2026-02-30` | Flag invalid date |
| 32 | Zero-value transaction | Flag for review |
| 41 | Text in amount | Flag nonnumeric |
| 45 | USD in UGX dataset | Flag currency mismatch; never aggregate without conversion |
| 59 | Blank amount | Flag missing |
| 63 | `Transprt` category typo | Flag unknown category |
| 78 | ` transport ` | Flag inconsistent whitespace/case |
| 84 | Blank/whitespace transaction ID | Flag missing identifier |
| 97 | `SOFTWARE` | Flag inconsistent case |
| 108 | 2027 transaction date | Flag outside expected period |
| 121 and 122 | Same transaction ID | Flag both, do not auto-delete |
| 143 | Fractional UGX amount | Flag fractional amount; review rounding policy |
| 177 | Missing transaction type | Flag missing |
| 189 | `refund` transaction type | Flag unsupported type; decide treatment |
| 203 | Missing currency | Flag missing |
| 219 | Unknown category | Flag for mapping |
| 242 | Invalid date `31/11/2026` | Flag invalid/non-ISO |
| 261 | Comma-separated amount | Flag nonnumeric until parsing policy approved |
| 286 | Lowercase `ugx` | Flag currency normalization |

## Scope limits
The current skeleton flags most cases above and **flags fractional UGX values**. It treats every flagged row as excluded from dashboard totals until reviewed. This is conservative and intentionally not a substitute for accounting sign-off.
