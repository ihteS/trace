"""Evidence contracts for descriptive investigations."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Metric = Literal["sum", "mean", "median", "min", "max", "rows", "count", "unique", "missing", "columns"]
Operator = Literal["eq", "ne", "gt", "ge", "lt", "le"]


class Condition(BaseModel):
    """A literal restriction on one dataset field."""

    column: str
    operator: Operator
    value: str


class AnalysisPlan(BaseModel):
    """The exact bounded operation performed on this dataset."""

    metric: Metric
    column: str | None = None
    group: str | None = None
    condition: Condition | None = None
    direction: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=20, ge=1, le=20)
    planner: str


class AnalysisTrace(BaseModel):
    """Reproducible method and input coverage for a saved answer."""

    plan: AnalysisPlan
    sha256: str
    dataset_rows: int
    matched_rows: int
    group_count: int


class Evidence(BaseModel):
    """One measurement from the associated dataset profile."""

    id: str
    source: str
    column: str | None
    metric: str
    value: Decimal
    rows: int
    missing: int
    group_value: str | None = None
    record_numbers: list[int] = Field(default_factory=list)


class Finding(BaseModel):
    """A claim linked to one or more measurements."""

    claim: str
    evidence_ids: list[str] = Field(min_length=1)
