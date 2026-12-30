"""Reproduce the bundled fictional 2026 transaction fixture.

The recipe was reconstructed and verified against the supplied fixture in
Issue 2. It does not read customer data, use external services, or repair a
real dataset. CSV line numbers include the header (line 1).
"""
from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
from pathlib import Path
from random import Random
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "sample_data" / "synthetic_transactions.csv"

SEED = 2027
REPORTING_YEAR = 2026
ROW_COUNT = 300
FIELDS = (
    "transaction_id",
    "transaction_date",
    "transaction_type",
    "category",
    "amount_ugx",
    "description",
    "currency",
)
INCOME_CATEGORIES = ("Sales", "Consulting", "Training")
EXPENSE_CATEGORIES = ("Rent", "Transport", "Utilities", "Supplies", "Software", "Marketing")

# One intentional cell mutation per listed line. The duplicate at line 122
# also causes line 121 to be flagged, so 21 mutations affect 22 records.
DEFECTS = (
    (13, "transaction_date", ""),
    (16, "amount_ugx", "-45000"),
    (27, "transaction_date", "2026-02-30"),
    (32, "amount_ugx", "0"),
    (41, "amount_ugx", "not_available"),
    (45, "currency", "USD"),
    (59, "amount_ugx", ""),
    (63, "category", "Transprt"),
    (78, "category", " transport "),
    (84, "transaction_id", "  "),
    (97, "category", "SOFTWARE"),
    (108, "transaction_date", "2027-01-03"),
    (122, "transaction_id", "TXN-0120"),
    (143, "amount_ugx", "15000.75"),
    (177, "transaction_type", ""),
    (189, "transaction_type", "refund"),
    (203, "currency", ""),
    (219, "category", "Other / Uncategorized"),
    (242, "transaction_date", "31/11/2026"),
    (261, "amount_ugx", "1,250,000"),
    (286, "currency", "ugx"),
)


def generate_rows(*, include_defects: bool = True) -> list[dict[str, str]]:
    """Build 300 independent fictional records in deterministic ID order."""
    rng = Random(SEED)
    start = date(REPORTING_YEAR, 1, 1)
    days = (date(REPORTING_YEAR + 1, 1, 1) - start).days
    rows: list[dict[str, str]] = []

    for number in range(1, ROW_COUNT + 1):
        kind = "income" if rng.random() < 0.37 else "expense"
        categories = INCOME_CATEGORIES if kind == "income" else EXPENSE_CATEGORIES
        category = rng.choice(categories)
        recorded_date = start + timedelta(days=rng.randrange(days))
        amount = rng.randint(25, 1500) * 1000
        rows.append(
            {
                "transaction_id": f"TXN-{number:04d}",
                "transaction_date": recorded_date.isoformat(),
                "transaction_type": kind,
                "category": category,
                "amount_ugx": str(amount),
                "description": f"Sample {category.lower()} transaction",
                "currency": "UGX",
            }
        )

    if include_defects:
        for line, field, value in DEFECTS:
            rows[line - 2][field] = value

    return rows


def generate_csv() -> bytes:
    """Return the canonical UTF-8, CRLF-terminated dirty CSV byte-for-byte."""
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(generate_rows())
    return stream.getvalue().encode("utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Destination CSV (defaults to the bundled fixture).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify an existing CSV matches the generator without writing anything.",
    )
    args = parser.parse_args(argv)
    data = generate_csv()
    output = args.output

    try:
        if output.exists():
            if output.read_bytes() != data:
                parser.exit(1, f"ERROR: {output} differs from the generated fixture. "
                            "The existing file was not changed. Choose a new output path.\n")
            action = "Verified"
        elif args.check:
            parser.exit(1, f"ERROR: {output} does not exist.\n")
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation also prevents overwriting a file created
            # between the existence check and this operation.
            with output.open("xb") as handle:
                handle.write(data)
            action = "Created"
    except OSError as exc:
        parser.exit(1, f"ERROR: {exc}\n")

    print(f"{action}: {output} ({ROW_COUNT} synthetic rows)")
    print(f"SHA-256: {sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
