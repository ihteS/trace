"""Bounded descriptive measurements over validated local records."""

import operator
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, localcontext
from statistics import median

from app.agents.state import InvestigationState
from app.core.config import get_settings
from app.data_processing.records import digest, records
from app.schemas.analytics import AnalysisPlan, Condition, Evidence

OPERATORS = {
    "eq": operator.eq,
    "ne": operator.ne,
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
}
LABELS = {
    "rows": "Row count",
    "columns": "Column count",
    "count": "Nonempty count",
    "missing": "Missing",
    "unique": "Distinct count",
    "sum": "Total",
    "mean": "Mean",
    "min": "Minimum",
    "max": "Maximum",
    "median": "Median",
}


@dataclass(slots=True)
class Bucket:
    """Source coverage and values for one group."""

    rows: int = 0
    values: list[str] = field(default_factory=list)
    examples: list[int] = field(default_factory=list)

    def add(self, value: str, index: int, metric: str) -> None:
        """Keep up to three record numbers contributing to the result."""
        self.rows += 1
        if value:
            self.values.append(value)
        if len(self.examples) < 3 and bool(value) != (metric == "missing"):
            self.examples.append(index)

    def measure(self, metric: str, width: int, numeric: bool) -> Decimal | None:
        """Compute only the requested operation. Empty numeric groups have no result."""
        counts = {
            "rows": self.rows,
            "columns": width,
            "count": len(self.values),
            "missing": self.rows - len(self.values),
        }
        if metric in counts:
            return Decimal(counts[metric])
        if metric == "unique":
            return Decimal(len(set(map(Decimal, self.values)) if numeric else set(self.values)))
        if not self.values:
            return None
        numbers = [Decimal(value) for value in self.values]
        if metric == "mean":
            total = sum(numbers, Decimal(0))
            with localcontext() as context:
                context.prec = 15
                return total / len(numbers)
        return {"min": min, "max": max, "median": median, "sum": sum}[metric](numbers)


def _matches(value: str, condition: Condition, numeric: bool) -> bool:
    if not value:
        return False
    compare = OPERATORS[condition.operator]
    if numeric:
        return compare(Decimal(value), Decimal(condition.value))
    return compare(value.casefold(), condition.value.casefold())


def _scan(state: InvestigationState, plan: AnalysisPlan) -> dict[str | None, Bucket]:
    fields = {col.name: col.dtype for col in state["profile"].columns}
    grouped: dict[str | None, Bucket] = defaultdict(Bucket)
    condition = plan.condition
    with closing(records(state["path"])) as source:
        headers = next(source)
        if headers != list(fields):
            raise ValueError("The source headers changed. Please upload the file again.")
        offsets = {name: i for i, name in enumerate(headers)}
        for index, row in enumerate(source, 1):
            if condition and not _matches(
                row[offsets[condition.column]], condition, fields[condition.column] == "number"
            ):
                continue
            key = row[offsets[plan.group]] if plan.group else None
            if key and len(key) > 512:
                raise ValueError("Choose a grouping column with shorter labels.")
            value = row[offsets[plan.column]] if plan.column else "1"
            grouped[key].add(value, index, plan.metric)
        if index != state["profile"].row_count:
            raise ValueError("The source record count changed. Please upload the file again.")
    if not grouped:
        raise ValueError("No records matched that condition. Check its value and spelling.")
    return grouped


def calculate(state: InvestigationState) -> InvestigationState:
    """Verify file identity, scan one upload and return sorted, bounded numerical evidence."""
    plan, path, profile = state["plan"], state["path"], state["profile"]
    try:
        if path.stat().st_size > get_settings().max_upload_bytes:
            raise ValueError("The source exceeds the upload limit.")
        checksum = digest(path)
        if profile.sha256 and profile.sha256 != checksum:
            raise ValueError("The uploaded file changed. Upload it again before investigating.")
        buckets = _scan(state, plan)
        if digest(path) != checksum:
            raise ValueError("The file changed during analysis. Upload it again.")
    except (OSError, InvalidOperation) as exc:
        raise ValueError("The source file is unavailable or has changed. Upload it again.") from exc

    numeric = any(c.name == plan.column and c.dtype == "number" for c in profile.columns)
    ranked = []
    with localcontext() as context:
        context.prec = 280
        for label, bucket in buckets.items():
            value = bucket.measure(plan.metric, len(profile.columns), numeric)
            if value is not None:
                ranked.append((label, value))
    if not ranked:
        raise ValueError("There are no nonempty numeric values for this question.")
    ranked.sort(key=lambda pair: pair[1], reverse=plan.direction == "desc")
    evidence = []
    for i, (label, value) in enumerate(ranked[: plan.limit], start=1):
        bucket = buckets[label]
        evidence.append(
            Evidence(
                id=f"E{i}",
                source=state["filename"],
                metric=LABELS[plan.metric],
                value=value,
                column=plan.column,
                rows=bucket.rows,
                missing=bucket.rows - len(bucket.values),
                group_value=label,
                record_numbers=bucket.examples,
            )
        )
    return {
        "measurements": evidence,
        "matched_rows": sum(b.rows for b in buckets.values()),
        "group_count": len(ranked),
        "sha256": checksum,
    }
