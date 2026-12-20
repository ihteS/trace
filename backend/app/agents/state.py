"""Shared investigation state contract."""

from pathlib import Path
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analytics import AnalysisPlan, Evidence, Finding, Metric, Operator
from app.schemas.dataset import ProfileMetadata


class Proposal(BaseModel):
    """Untrusted model output, checked before reading any records."""

    model_config = ConfigDict(extra="forbid")
    metric: Metric | Literal["unsupported"]
    column: str
    group: str
    filter_column: str
    operator: Operator | Literal[""]
    value: str = Field(max_length=240)


class InvestigationState(TypedDict, total=False):
    """Typed workflow inputs and evidence-backed outputs."""

    profile: ProfileMetadata
    plan: AnalysisPlan
    path: Path
    matched_rows: int
    group_count: int
    sha256: str
    filename: str
    measurements: list[Evidence]
    answers: list[Finding]
    dataset_metadata: dict[str, Any]
    question: str
    generated_sql: str
    query_results: list[dict[str, Any]]
    statistical_results: dict[str, Any]
    ml_results: dict[str, Any]
    visualizations: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    findings: list[dict[str, Any]]
    validation_errors: list[str]
    execution_metadata: dict[str, Any]
