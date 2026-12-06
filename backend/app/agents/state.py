"""Shared investigation state contract."""
from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    """Values exchanged by future graph nodes; outputs require evidence."""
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
