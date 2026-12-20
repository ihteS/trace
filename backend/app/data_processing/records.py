"""Shared input checks for profiling and later row-level calculations."""

import hashlib
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

from app.data_processing.loader import MAX_CELLS, MAX_COLUMNS, MAX_ROWS, read_rows


def digest(path: Path) -> str:
    """Identify the precise uploaded bytes behind a measurement."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _clean(value: object) -> str:
    text = "" if value is None else str(value).strip()
    if "\x00" in text or len(text) > 32_767:
        raise ValueError("The dataset contains binary data or an oversized cell.")
    return text


def records(path: Path) -> Iterator[list[str]]:
    """Yield the header followed by nonempty records, preserving source order."""
    with closing(read_rows(path)) as source:
        headers = [_clean(value) for value in next(source, [])]
        if not 1 <= len(headers) <= MAX_COLUMNS or any(not name or len(name) > 128 for name in headers):
            raise ValueError("Provide 1–256 named columns with headers up to 128 characters.")
        if len({name.casefold() for name in headers}) != len(headers):
            raise ValueError("Column names must be unique.")
        yield headers
        rows = 0
        for index, values in enumerate(source, start=1):
            if index > MAX_ROWS or index * len(headers) > MAX_CELLS:
                raise ValueError("Limit the dataset to 100,000 rows and 2 million cells.")
            if not values:
                continue
            if len(values) != len(headers):
                raise ValueError(f"Data row {index} does not match the header width.")
            cells = [_clean(value) for value in values]
            if any(cells):
                rows += 1
                yield cells
        if not rows:
            raise ValueError("Include a header and at least one nonempty data row.")
