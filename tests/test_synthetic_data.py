"""Issue 2: deterministic fixture, raw defect contract and safe regeneration."""
from collections import Counter
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import csv
import subprocess
import sys

import pandas as pd
import pytest

from src.cleaning import analysis_rows
from src.quality import assess, valid_metrics
from src.synthetic_data import generate_csv, generate_rows

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "sample_data" / "synthetic_transactions.csv"
FIXTURE_SHA256 = "e8265e1c62b42aa6f1373285a362f153089469849133ef793e57c95350bd3273"
EXPECTED_FIELDS = [
    "transaction_id", "transaction_date", "transaction_type", "category",
    "amount_ugx", "description", "currency",
]
# Independent specification of all intentionally changed cells in the original fixture.
EXPECTED_MUTATIONS = {
    (13, "transaction_date"): "",
    (16, "amount_ugx"): "-45000",
    (27, "transaction_date"): "2026-02-30",
    (32, "amount_ugx"): "0",
    (41, "amount_ugx"): "not_available",
    (45, "currency"): "USD",
    (59, "amount_ugx"): "",
    (63, "category"): "Transprt",
    (78, "category"): " transport ",
    (84, "transaction_id"): "  ",
    (97, "category"): "SOFTWARE",
    (108, "transaction_date"): "2027-01-03",
    (122, "transaction_id"): "TXN-0120",
    (143, "amount_ugx"): "15000.75",
    (177, "transaction_type"): "",
    (189, "transaction_type"): "refund",
    (203, "currency"): "",
    (219, "category"): "Other / Uncategorized",
    (242, "transaction_date"): "31/11/2026",
    (261, "amount_ugx"): "1,250,000",
    (286, "currency"): "ugx",
}
# The duplicated ID makes the previous row a quality issue too.
EXPECTED_FLAGGED_CELLS = set(EXPECTED_MUTATIONS) | {(121, "transaction_id")}


def test_reproduces_original_fixture_byte_for_byte():
    generated = generate_csv()
    assert generated == generate_csv() == FIXTURE.read_bytes()
    assert sha256(generated).hexdigest() == FIXTURE_SHA256
    assert generated.count(b"\r\n") == 301


def test_raw_csv_schema_and_defects():
    reader = csv.DictReader(generate_csv().decode("utf-8").splitlines())
    rows = list(reader)
    assert reader.fieldnames == EXPECTED_FIELDS
    assert len(rows) == 300
    for (line, field), raw in EXPECTED_MUTATIONS.items():
        assert rows[line - 2][field] == raw
    assert rows[119]["transaction_id"] == rows[120]["transaction_id"] == "TXN-0120"


def test_clean_recipe_has_valid_schema_and_synthetic_values():
    clean = generate_rows(include_defects=False)
    categories = {
        "income": {"Sales", "Consulting", "Training"},
        "expense": {"Rent", "Transport", "Utilities", "Supplies", "Software", "Marketing"},
    }
    assert len(clean) == 300
    assert [row["transaction_id"] for row in clean] == [f"TXN-{i:04d}" for i in range(1, 301)]
    for row in clean:
        assert list(row) == EXPECTED_FIELDS
        assert date.fromisoformat(row["transaction_date"]).year == 2026
        assert row["transaction_type"] in categories
        assert row["category"] in categories[row["transaction_type"]]
        amount = int(row["amount_ugx"])
        assert 25_000 <= amount <= 1_500_000 and amount % 1000 == 0
        assert row["currency"] == "UGX"
        assert row["description"] == f"Sample {row['category'].lower()} transaction"
    assert assess(pd.DataFrame(clean, dtype="string")).empty


def test_only_specified_cells_are_mutated_and_descriptions_unchanged():
    clean = generate_rows(include_defects=False)
    dirty = generate_rows()
    actual = {
        (line, field): after[field]
        for line, (before, after) in enumerate(zip(clean, dirty), start=2)
        for field in EXPECTED_FIELDS
        if before[field] != after[field]
    }
    assert actual == EXPECTED_MUTATIONS
    assert len(actual) == 21
    assert [row["description"] for row in dirty] == [row["description"] for row in clean]


def test_quality_engine_finds_exact_flagged_cells_and_excludes_records():
    dataset = pd.read_csv(BytesIO(generate_csv()), dtype="string")
    before = dataset.copy(deep=True)
    issues = assess(dataset)
    flagged = set(zip(issues["csv_row"], issues["field"]))
    assert flagged == EXPECTED_FLAGGED_CELLS
    assert len(issues) == 26  # Four blank fields also receive a secondary issue.
    assert issues["csv_row"].nunique() == 22
    assert Counter(issues["csv_row"])[121] == Counter(issues["csv_row"])[122] == 1
    assert len(analysis_rows(dataset)) == 278
    assert valid_metrics(dataset, issues) == {
        "income": 93_240_000, "expenses": 119_989_000,
        "net": -26_749_000, "count": 278,
    }
    pd.testing.assert_frame_equal(dataset, before)


def run_generator(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "src.synthetic_data", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_check_is_read_only():
    before = FIXTURE.read_bytes()
    result = run_generator("--check")
    assert result.returncode == 0, result.stderr
    assert FIXTURE_SHA256 in result.stdout
    assert FIXTURE.read_bytes() == before


def test_cli_writes_new_output_and_verifies_it(tmp_path):
    output = tmp_path / "new" / "synthetic_transactions.csv"
    result = run_generator("--output", str(output))
    assert result.returncode == 0, result.stderr
    assert output.read_bytes() == FIXTURE.read_bytes()
    assert run_generator("--check", "--output", str(output)).returncode == 0
    before = output.stat().st_mtime_ns
    assert run_generator("--output", str(output)).returncode == 0
    assert output.stat().st_mtime_ns == before


@pytest.mark.parametrize("check", [False, True])
def test_cli_refuses_to_overwrite_different_file(tmp_path, check):
    output = tmp_path / "existing.csv"
    original = b"existing,content\n"
    output.write_bytes(original)
    args = ["--output", str(output)] + (["--check"] if check else [])
    result = run_generator(*args)
    assert result.returncode != 0
    assert output.read_bytes() == original


def test_cli_check_rejects_missing_without_creating_it(tmp_path):
    output = tmp_path / "does-not-exist.csv"
    assert run_generator("--check", "--output", str(output)).returncode != 0
    assert not output.exists()
