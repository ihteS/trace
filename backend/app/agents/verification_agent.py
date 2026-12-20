"""Build a human-readable answer exclusively from measured values."""

from app.agents.state import InvestigationState
from app.schemas.analytics import Finding

SYMBOLS = {"eq": "=", "ne": "≠", "gt": ">", "ge": "≥", "lt": "<", "le": "≤"}


def run(state: InvestigationState) -> InvestigationState:
    """Check evidence coverage and construct a claim without model-authored prose."""
    plan, evidence = state["plan"], state["measurements"]
    if not evidence or not 0 < state["matched_rows"] <= state["profile"].row_count:
        raise ValueError("Unable to verify the number of matching records.")
    for entry in evidence:
        if not entry.value.is_finite() or entry.column != plan.column or not 0 <= entry.missing <= entry.rows:
            raise ValueError("The source measurements could not be verified.")
    first = evidence[0]
    name = f"{first.metric.lower()} of {plan.column}" if plan.column else first.metric.lower()
    restriction = ""
    if condition := plan.condition:
        restriction = f"{condition.column} {SYMBOLS[condition.operator]} {condition.value}"
    prefix = f"For {restriction}, " if restriction else ""
    if plan.group:
        label = first.group_value or "(blank)"
        side = "highest" if plan.direction == "desc" else "lowest"
        claim = f"{prefix}{label} has the {side} {name} ({first.value})."
    elif plan.metric == "rows" and plan.condition:
        claim = f"{first.value} of {state['profile'].row_count} rows match {restriction}."
    else:
        claim = f"{prefix}{'the' if prefix else 'The'} {name} is {first.value}."
    finding = Finding(claim=claim, evidence_ids=[entry.id for entry in evidence])
    return {"answers": [finding]}
