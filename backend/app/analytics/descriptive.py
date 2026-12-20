"""Bounded descriptive measurements over validated local records."""

import operator
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date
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
    if condition.operator not in {"eq", "ne"}:
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value:
                raise ValueError
        except ValueError as exc:
            raise ValueError("Ordered text comparisons require dates in YYYY-MM-DD format.") from exc
        return compare(parsed, date.fromisoformat(condition.value))
    return compare(value.casefold(), condition.value.casefold())


def _scan(state: InvestigationState, plan: AnalysisPlan) -> dict[str | None, list[Bucket]]:
    fields = {col.name: col.dtype for col in state["profile"].columns}
    grouped: dict[str | None, list[Bucket]] = defaultdict(lambda: [Bucket() for _ in plan.measures])
    combine = all if plan.filter_mode == "all" else any
    with closing(records(state["path"])) as source:
        headers = next(source)
        if headers != list(fields):
            raise ValueError("The source headers changed. Please upload the file again.")
        offsets = {name: i for i, name in enumerate(headers)}
        for index, row in enumerate(source, 1):
            if plan.filters and not combine(
                _matches(row[offsets[c.column]], c, fields[c.column] == "number") for c in plan.filters
            ):
                continue
            key = row[offsets[plan.group]] if plan.group else None
            if key and len(key) > 512:
                raise ValueError("Choose a grouping column with shorter labels.")
            for bucket, measure in zip(grouped[key], plan.measures, strict=True):
                value = row[offsets[measure.column]] if measure.column else "1"
                bucket.add(value, index, measure.metric)
        if index != state["profile"].row_count:
            raise ValueError("The source record count changed. Please upload the file again.")
    if not grouped:
        raise ValueError("No records matched these filters. Check the values and spelling.")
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

    numeric = {c.name for c in profile.columns if c.dtype == "number"}
    ranked = []
    with localcontext() as context:
        context.prec = 280
        for label, group in buckets.items():
            value = group[0].measure(plan.metric, len(profile.columns), plan.column in numeric)
            if value is not None:
                ranked.append((label, value))
    if not ranked:
        raise ValueError("There are no nonempty numeric values for this question.")
    ranked.sort(key=lambda pair: pair[1], reverse=plan.direction == "desc")
    evidence = []
    with localcontext() as context:
        context.prec = 280
        for index, measure in enumerate(plan.measures):
            for label, primary in ranked[: plan.limit]:
                bucket = buckets[label][index]
                value = (
                    primary
                    if index == 0
                    else bucket.measure(measure.metric, len(profile.columns), measure.column in numeric)
                )
                if value is None:
                    continue
                evidence.append(
                    Evidence(
                        id=f"E{len(evidence) + 1}",
                        source=state["filename"],
                        metric=LABELS[measure.metric],
                        value=value,
                        column=measure.column,
                        rows=bucket.rows,
                        missing=bucket.rows - len(bucket.values),
                        measure_index=index,
                        group_value=label,
                        record_numbers=bucket.examples,
                    )
                )
    return {
        "measurements": evidence,
        "matched_rows": sum(group[0].rows for group in buckets.values()),
        "group_count": len(ranked),
        "sha256": checksum,
    }
