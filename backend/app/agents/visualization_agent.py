"""Select evidence-backed views without generating chart code."""

from app.agents.state import InvestigationState
from app.schemas.analytics import Chart, Evidence


def charts_for(entries: list[Evidence], grouped: bool, filtered: bool) -> list[Chart]:
    """Keep each grouped metric on its own scale and preserve the common rank order."""
    if not entries:
        return []
    if grouped:
        series: dict[int, list[str]] = {}
        for entry in entries:
            series.setdefault(entry.measure_index, []).append(entry.id)
        return [Chart(kind="groups", evidence_ids=ids) for ids in series.values()]
    if len(entries) > 1:
        return [Chart(kind="comparison", evidence_ids=[entry.id for entry in entries])]
    if filtered:
        return [Chart(kind="coverage", evidence_ids=[entries[0].id])]
    return []


def run(state: InvestigationState) -> InvestigationState:
    """Create chart references only after verification."""
    plan = state["plan"]
    entries = state["measurements"]
    if not entries or {e.id for e in entries} != {ref for a in state["answers"] for ref in a.evidence_ids}:
        raise ValueError("Chart data must match verified findings.")
    return {"visualizations": charts_for(entries, plan.group is not None, bool(plan.filters))}
