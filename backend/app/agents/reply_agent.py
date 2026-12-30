"""Compose conversational replies without accepting free-form analytical claims."""

from app.agents.state import InvestigationState
from app.llm import provider
from app.schemas.analytics import AnalysisPlan

METHOD = {
    "mean": "I added the nonblank values and divided by the number of those values.",
    "sum": "I added the nonblank values.",
    "median": "I sorted the nonblank values and took the middle value or the mean of the middle pair.",
    "min": "I took the smallest nonblank value.",
    "max": "I took the largest nonblank value.",
    "rows": "I counted the matching records, including those with missing cells.",
    "columns": "I counted the headers in the file.",
    "missing": "I counted blank cells in the selected column.",
    "count": "I counted nonblank cells in the selected column.",
    "unique": "I counted each distinct nonblank value once.",
}


def _details(state: InvestigationState) -> dict[str, str]:
    plan = state["plan"]
    entries = [e for e in state["measurements"] if e.measure_index == 0]
    first = entries[0]
    method = METHOD[plan.metric]
    if plan.group:
        method += f" I did this separately for each {plan.group} group."
    if state.get("explain"):
        return {"Explain the calculation.": method}
    options = {}
    if plan.group and len(entries) > 1:
        second = entries[1]
        label = second.group_value or "(blank)"
        if first.value != second.value:
            options["Next in the ranking is {group} at {value}."] = f"Next in the ranking is {label} at {second.value}."
            options["For comparison, {group} recorded {value}."] = f"For comparison, {label} recorded {second.value}."
        else:
            options["The first two groups are tied."] = "The first two groups are tied."
    if plan.filters and plan.metric != "rows":
        matched, total = state["matched_rows"], state["profile"].row_count
        options["Your filters matched {matched} of {total} rows."] = f"Your filters matched {matched} of {total} rows."
    if not plan.group and plan.metric in {"mean", "sum", "median", "min", "max"}:
        used = first.rows - first.missing
        options["I used {count} nonblank values."] = f"I used {used} nonblank value{'s' if used != 1 else ''}."
        if first.missing:
            options["I skipped {missing} blank cells."] = f"I skipped {first.missing} blank cell" + (
                "s." if first.missing != 1 else "."
            )
    if plan.group:
        options["I ranked {count} groups."] = f"I ranked {state['group_count']} groups."
    options["Explain the calculation."] = method
    return options


def _suggestions(plan: AnalysisPlan, explain: bool) -> list[str]:
    questions = []
    if plan.group:
        questions.extend(["Bottom 3" if plan.direction == "desc" else "Top 3", "Overall"])
    if plan.filters:
        questions.append("Remove filters")
    if len(plan.measures) == 1 and plan.metric in {"mean", "sum", "median", "min", "max"}:
        questions.append("What about the median?" if plan.metric == "mean" else "What about the average?")
    if not explain:
        questions.append("How did you calculate that?")
    if not questions:
        questions.append("How many columns?" if plan.metric == "rows" else "How many rows?")
    return questions


def run(state: InvestigationState) -> InvestigationState:
    """Only render recognized outputs, with deterministic support if generation fails."""
    details = _details(state)
    suggestions = _suggestions(state["plan"], state.get("explain", False))
    detail = next(iter(details))
    result: InvestigationState = {"follow_up": suggestions[0]}
    try:
        draft = provider.compose(state["question"], list(details), suggestions)
        if draft.detail in details and draft.suggestion in suggestions:
            detail = draft.detail
            result["follow_up"] = draft.suggestion
            result["reply_model"] = provider.model_id()
    except (provider.ModelUnavailable, ValueError):
        pass
    first, *others = state["answers"]
    claim = first.claim if first.claim.endswith(".") else first.claim + "."
    result["answers"] = [first.model_copy(update={"claim": f"{claim} {details[detail]}"}), *others]
    return result
