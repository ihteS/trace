"""Read bounded rows without executing spreadsheet formulas."""

import csv
from collections.abc import Iterator
from pathlib import Path
from zipfile import ZipFile

import xlrd
from openpyxl import load_workbook

MAX_ROWS = 100_000
MAX_COLUMNS = 256
MAX_CELLS = 2_000_000


def _xlsx_rows(path: Path) -> Iterator[list]:
    with ZipFile(path) as archive:
        parts = archive.infolist()
        if len(parts) > 2000 or sum(part.file_size for part in parts) > 50_000_000:
            raise ValueError("Excel workbook exceeds the expanded size limit.")
        if "xl/workbook.xml" not in archive.namelist() or any(
            part.filename.endswith("vbaProject.bin") for part in parts
        ):
            raise ValueError("Choose a valid macro-free XLSX workbook.")

    workbook = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        sheet = workbook.worksheets[0]
        if not sheet.max_column or sheet.max_column > MAX_COLUMNS or (sheet.max_row or 0) > MAX_ROWS + 1:
            raise ValueError("Check the worksheet dimensions (100,000 rows and 256 columns maximum).")
        for row in sheet.iter_rows():
            if any(cell.data_type in {"f", "e"} for cell in row):
                raise ValueError("Replace Excel formulas and errors with values before uploading.")
            yield [cell.value for cell in row]
    finally:
        workbook.close()


def _xls_rows(path: Path) -> Iterator[list]:
    workbook = xlrd.open_workbook(str(path), on_demand=True)
    try:
        sheet = workbook.sheet_by_index(0)
        for index in range(sheet.nrows):
            if xlrd.XL_CELL_ERROR in sheet.row_types(index):
                raise ValueError("Resolve spreadsheet errors before uploading.")
            yield sheet.row_values(index)
    finally:
        workbook.release_resources()


def read_rows(path: Path) -> Iterator[list]:
    """Stream UTF-8 comma-separated rows or the first worksheet."""
    if path.suffix == ".csv":
        try:
            with path.open(encoding="utf-8-sig", newline="") as source:
                yield from csv.reader(source, strict=True)
        except (UnicodeError, csv.Error) as exc:
            raise ValueError("Choose a UTF-8 CSV with valid quoting and shorter fields.") from exc
        return

    try:
        yield from (_xlsx_rows(path) if path.suffix == ".xlsx" else _xls_rows(path))
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Cannot read this workbook. Choose a valid, unencrypted Excel file.") from exc
