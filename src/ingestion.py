"""Bounded, explicit CSV/XLSX ingestion and lossless field mapping."""
from __future__ import annotations

import csv
import io
from itertools import chain
from pathlib import Path
import zipfile

import pandas as pd
from src.quality import REQUIRED

FIELDS = ["transaction_id", "transaction_date", "transaction_type", "category", "amount_ugx", "description", "currency"]
MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 100
MAX_XLSX_EXPANSION = 80 * 1024 * 1024
ALIASES = {
    "transaction_id": ("id", "transaction id", "reference", "ref"),
    "transaction_date": ("date", "transaction date", "posted date"),
    "transaction_type": ("type", "transaction type", "direction"),
    "category": ("category", "account", "classification"),
    "amount_ugx": ("amount", "amount ugx", "value", "ugx"),
    "description": ("description", "memo", "notes", "details"),
    "currency": ("currency", "ccy", "currency code"),
}


class IngestionError(ValueError):
    """Safe, user-facing validation error."""


def validate_upload(name: str, raw: bytes) -> str:
    if not raw:
        raise IngestionError("The selected file is empty.")
    if len(raw) > MAX_BYTES:
        raise IngestionError("File exceeds the 10 MB limit.")
    suffix = Path(name).suffix.lower()
    if suffix not in (".csv", ".xlsx"):
        raise IngestionError("Only CSV and XLSX files are supported.")
    if suffix == ".xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                entries = archive.infolist()
                if len(entries) > 2000 or sum(x.file_size for x in entries) > MAX_XLSX_EXPANSION:
                    raise IngestionError("Workbook expands beyond the supported size.")
                if "xl/workbook.xml" not in archive.namelist():
                    raise IngestionError("This is not a valid XLSX workbook.")
                if any(x.flag_bits & 1 for x in entries):
                    raise IngestionError("Encrypted workbooks are not supported.")
        except zipfile.BadZipFile:
            raise IngestionError("This is not a valid XLSX workbook.") from None
    elif b"\x00" in raw or raw.startswith(b"PK\x03\x04"):
        raise IngestionError("CSV must be a UTF-8 text file, not a binary workbook.")
    return suffix


def sheet_names(name: str, raw: bytes) -> list[str]:
    if validate_upload(name, raw) != ".xlsx":
        return []
    try:
        with pd.ExcelFile(io.BytesIO(raw), engine="openpyxl") as book:
            return list(book.sheet_names)
    except Exception:
        raise IngestionError("Workbook could not be opened. Check that it is a valid, unencrypted XLSX file.") from None


def _header(values) -> list[str]:
    columns = [str(x).strip() if pd.notna(x) else "" for x in values]
    if not columns or len(columns) > MAX_COLUMNS or any(not x for x in columns):
        raise IngestionError("Use a nonempty header with at most 100 named columns.")
    if len(set(columns)) != len(columns):
        raise IngestionError("Duplicate column names are not supported; rename them in the source file.")
    return columns


def read_upload(name: str, raw: bytes, sheet: str | None = None) -> pd.DataFrame:
    suffix = validate_upload(name, raw)
    try:
        if suffix == ".csv":
            reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
            header = _header(next(reader, []))
            rows = []
            for row in reader:
                if not row:
                    continue
                if len(row) != len(header):
                    raise IngestionError("CSV has a record with a different number of fields than its header.")
                if len(rows) >= MAX_ROWS:
                    raise IngestionError("File exceeds the 50,000-record limit.")
                rows.append(row)
            result = pd.DataFrame(rows, columns=header, dtype="string").replace("", pd.NA)
        else:
            with pd.ExcelFile(io.BytesIO(raw), engine="openpyxl") as book:
                if sheet not in book.sheet_names:
                    raise IngestionError("Select an existing worksheet.")
                frame = pd.read_excel(book, sheet_name=sheet, header=None, dtype=object, nrows=MAX_ROWS + 2)
            if frame.empty:
                raise IngestionError("The selected worksheet is empty.")
            if len(frame) > MAX_ROWS + 1:
                raise IngestionError("Worksheet exceeds the 50,000-record limit.")
            header = _header(frame.iloc[0])
            result = frame.iloc[1:].copy()
            result.columns = header
            # ISO dates for true Excel date cells, not arbitrary text dates.
            from datetime import datetime, date
            result = result.map(lambda x: x.date().isoformat() if isinstance(x, datetime) and x.time().isoformat() == "00:00:00" else x.isoformat() if isinstance(x, date) and not isinstance(x, datetime) else x)
            result = result.astype("string")
        if result.empty:
            raise IngestionError("The file contains headers but no transaction records.")
        return result.reset_index(drop=True)
    except IngestionError:
        raise
    except UnicodeDecodeError:
        raise IngestionError("CSV must be encoded as UTF-8. Save the file as CSV UTF-8 and retry.") from None
    except Exception:
        raise IngestionError("Unable to read this file. Check its format and structure.") from None


def default_mapping(columns) -> dict[str, str | None]:
    normalized = {str(c).strip().casefold().replace("_", " "): c for c in columns}
    return {field: next((normalized[key] for key in (field.replace("_", " "), *ALIASES[field]) if key in normalized), None) for field in FIELDS}


def map_fields(source: pd.DataFrame, mapping: dict[str, str | None]) -> pd.DataFrame:
    missing = [field for field in REQUIRED if not mapping.get(field)]
    if missing:
        raise IngestionError("Map required fields: " + ", ".join(missing))
    selected = [mapping.get(f) for f in FIELDS if mapping.get(f) is not None]
    if len(selected) != len(set(selected)):
        raise IngestionError("A source column cannot map to multiple transaction fields.")
    if any(col not in source.columns for col in selected):
        raise IngestionError("A mapped column is missing from this source.")
    return pd.DataFrame({field: source[mapping[field]].astype("string") if mapping.get(field) else pd.Series(pd.NA, index=source.index, dtype="string") for field in FIELDS}).reset_index(drop=True)


def export_xlsx(frame: pd.DataFrame) -> bytes:
    """Write cell content as text, never executable Excel formulas."""
    from openpyxl import Workbook
    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Transactions")
    from openpyxl.cell import WriteOnlyCell
    for row in chain([list(frame.columns)], frame.itertuples(index=False, name=None)):
        cells = []
        for value in row:
            cell = WriteOnlyCell(ws, value="" if pd.isna(value) else str(value))
            cell.data_type = "s"
            cells.append(cell)
        ws.append(cells)
    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()
