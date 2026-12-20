"""Build answers exclusively from recorded measurements."""

from app.agents.state import InvestigationState
from app.analytics.descriptive import LABELS
from app.schemas.analytics import Evidence, Finding

SYMBOLS = {"eq": "=", "ne": "≠", "gt": ">", "ge": "≥", "lt": "<", "le": "≤"}


def _summarize(state: InvestigationState, entries: list[Evidence], index: int) -> Finding:
    plan = state["plan"]
    measure = plan.measures[index]
    if not entries:
        raise ValueError(f"No measured values for {measure.column} in the selected groups.")
    for entry in entries:
        if (
            not entry.value.is_finite()
            or entry.column != measure.column
            or entry.metric != LABELS[measure.metric]
            or not 0 <= entry.missing <= entry.rows <= state["matched_rows"]
        ):
            raise ValueError("The source measurements could not be verified.")
    first = entries[0]
    name = f"{first.metric.lower()} of {measure.column}" if measure.column else first.metric.lower()
    if plan.group:
        best = (max if plan.direction == "desc" else min)(entry.value for entry in entries)
        winners = [entry.group_value or "(blank)" for entry in entries if entry.value == best]
        side = "Highest" if plan.direction == "desc" else "Lowest"
        scope = " among displayed groups" if index and state["group_count"] > plan.limit else ""
        label = ", ".join(winners[:3])
        if len(winners) > 3:
            label += f" and {len(winners) - 3} more"
        claim = f"{side} {name}{scope} — {label} ({best})"
    elif measure.metric == "rows" and plan.filters:
        joiner = " and " if plan.filter_mode == "all" else " or "
        filters = joiner.join(f"{c.column} {SYMBOLS[c.operator]} {c.value}" for c in plan.filters)
        claim = f"{first.value} of {state['profile'].row_count} rows match {filters}."
    else:
        claim = f"The {name} is {first.value}."
    return Finding(claim=claim, evidence_ids=[entry.id for entry in entries])


def run(state: InvestigationState) -> InvestigationState:
    """Check coverage and derive a separate finding for each measure."""
    if not 0 < state["matched_rows"] <= state["profile"].row_count:
        raise ValueError("Unable to verify the number of matching records.")
    answers = []
    for index in range(len(state["plan"].measures)):
        entries = [e for e in state["measurements"] if e.measure_index == index]
        answers.append(_summarize(state, entries, index))
    return {"answers": answers}
