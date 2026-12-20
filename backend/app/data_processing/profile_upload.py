"""Calculate reproducible, bounded column statistics in one pass."""

import re
from contextlib import closing
from dataclasses import dataclass
from decimal import Decimal, localcontext
from pathlib import Path

from app.data_processing.records import digest, records
from app.schemas.dataset import ColumnProfile, ProfileMetadata

NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")


@dataclass
class _Column:
    name: str
    missing: int = 0
    numeric: bool = True
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    total: Decimal = Decimal(0)

    def record(self, value: str) -> None:
        if not value:
            self.missing += 1
        elif self.numeric:
            if len(value) > 64 or not NUMBER.fullmatch(value):
                self.numeric = False
                return
            number = Decimal(value)
            if abs(number.adjusted()) > 100:
                self.numeric = False
                return
            self.minimum = number if self.minimum is None else min(self.minimum, number)
            self.maximum = number if self.maximum is None else max(self.maximum, number)
            self.total += number

    def summarize(self, rows: int) -> ColumnProfile:
        count = rows - self.missing
        profile = ColumnProfile(name=self.name, dtype="text" if count else "empty", missing=self.missing)
        if count and self.numeric:
            profile.dtype = "number"
            profile.minimum = self.minimum
            profile.maximum = self.maximum
            profile.total = self.total
            with localcontext() as context:
                context.prec = 15
                profile.mean = self.total / count
        return profile


def profile_upload(path: Path) -> ProfileMetadata:
    """Validate headers, rectangular shape and cell limits before persisting a profile."""
    with closing(records(path)) as source, localcontext() as context:
        context.prec = 280
        columns = [_Column(name) for name in next(source)]
        rows = 0
        for rows, cells in enumerate(source, start=1):
            for column, cell in zip(columns, cells, strict=True):
                column.record(cell)
        return ProfileMetadata(
            row_count=rows, columns=[column.summarize(rows) for column in columns], sha256=digest(path)
        )
