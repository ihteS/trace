"""Evidence contracts for descriptive investigations."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, computed_field, model_validator

Metric = Literal["sum", "mean", "median", "min", "max", "rows", "count", "unique", "missing", "columns"]
Operator = Literal["eq", "ne", "gt", "ge", "lt", "le"]


class Condition(BaseModel):
    """A literal restriction on one dataset field."""

    column: str
    operator: Operator
    value: str = Field(min_length=1, max_length=240)


class Measure(BaseModel):
    """One aggregation and its input column."""

    metric: Metric
    column: str | None = None


class AnalysisPlan(BaseModel):
    """Measures on one shared population, ranked by the first measure."""

    measures: list[Measure] = Field(min_length=1, max_length=4)
    filters: list[Condition] = Field(default_factory=list, max_length=8)
    filter_mode: Literal["all", "any"] = "all"
    group: str | None = None
    direction: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=20, ge=1, le=20)
    planner: str

    @model_validator(mode="before")
    @classmethod
    def read_single_measure(cls, data):
        """Accept saved v1 plans and the original single-measure model planner."""
        if isinstance(data, dict) and "measures" not in data and "metric" in data:
            data = dict(data)
            data["measures"] = [{"metric": data["metric"], "column": data.get("column")}]
            data["filters"] = [data["condition"]] if data.get("condition") else []
        return data

    @computed_field
    @property
    def metric(self) -> Metric:
        """Expose the primary operation for existing API clients."""
        return self.measures[0].metric

    @computed_field
    @property
    def column(self) -> str | None:
        """Expose the primary column for existing API clients."""
        return self.measures[0].column

    @computed_field
    @property
    def condition(self) -> Condition | None:
        """Expose legacy single conditions without misrepresenting multiple filters."""
        return self.filters[0] if len(self.filters) == 1 else None


class AnalysisTrace(BaseModel):
    """Reproducible method and input coverage for a saved answer."""

    plan: AnalysisPlan
    sha256: str
    dataset_rows: int
    matched_rows: int
    group_count: int


class Evidence(BaseModel):
    """One saved measurement with contributing record examples."""

    id: str
    source: str
    column: str | None
    metric: str
    value: Decimal
    rows: int
    missing: int
    measure_index: int = Field(default=0, ge=0, le=3)
    group_value: str | None = None
    record_numbers: list[int] = Field(default_factory=list)


class Finding(BaseModel):
    """A claim linked to one or more measurements."""

    claim: str
    evidence_ids: list[str] = Field(min_length=1)


class Chart(BaseModel):
    """Charts reference measurements instead of duplicating numerical results."""

    kind: Literal["groups", "comparison", "coverage"]
    evidence_ids: list[str] = Field(min_length=1, max_length=20)
