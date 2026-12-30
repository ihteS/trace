"""Resolve bounded conversational edits to the previous server-verified calculation."""

import re

from app.agents.filters import field_pattern, parse_filters
from app.agents.state import InvestigationState
from app.schemas.analytics import AnalysisPlan, Condition, Measure
from app.schemas.dataset import ProfileMetadata

METRICS = {
    "average": "mean", "mean": "mean", "median": "median", "minimum": "min", "min": "min",
    "maximum": "max", "max": "max", "sum": "sum", "total": "sum", "missing": "missing",
    "count": "count", "distinct": "unique",
}
EXPLAIN = re.compile(
    r"(?:can you )?(?:explain (?:this|that|it|the (?:answer|result|calculation))|"
    r"how (?:did you (?:get|calculate|compute) (?:that|this|it|the answer)|was (?:that|this|it) calculated)|"
    r"show (?:me )?(?:the |your )?(?:work|calculation|method))", re.I
)
PREFIX = re.compile(
    r"^(?:(?:and|now|then|please|instead|what about|how about|do the same|same|show me|show|"
    r"can you|could you|give me|the)\s+)+", re.I
)


def _field(text: str, profile: ProfileMetadata) -> str | None:
    return next((c.name for c in profile.columns if re.fullmatch(field_pattern(c.name), text, re.I)), None)


def _edit(plan: AnalysisPlan, **changes) -> InvestigationState:
    revised = AnalysisPlan.model_validate({**plan.model_dump(), **changes, "planner": "Follow-up"})
    if revised.group and any(m.column == revised.group or m.metric == "columns" for m in revised.measures):
        raise ValueError("Choose a different grouping column or name a measure to group.")
    return {"plan": revised}


def _restrict(plan: AnalysisPlan, filters: list[Condition], mode: str) -> InvestigationState:
    if plan.metric == "columns":
        raise ValueError("Choose a row-based calculation before filtering.")
    # Switching a category keeps independent restrictions, without rewriting OR logic.
    replaced = {f.column for f in filters if f.operator == "eq"}
    keep = [f for f in plan.filters if f.column not in replaced or f.operator != "eq"]
    if keep and (mode == "any" or plan.filter_mode == "any"):
        raise ValueError("Restate all filters together to avoid mixing AND and OR.")
    if len(keep) + len(filters) > 8:
        raise ValueError("Use at most eight filter conditions.")
    return _edit(plan, filters=keep + filters, filter_mode=mode)


def resolve(query: str, state: InvestigationState) -> InvestigationState | None:
    """Inherit only typed measures, filters and ranking. Full questions start a fresh plan."""
    plan = state.get("previous")
    if not plan:
        return None
    profile = state["profile"]
    if EXPLAIN.fullmatch(query):
        return {**_edit(plan), "explain": True}
    text = re.sub(r"\s+instead$", "", PREFIX.sub("", query), flags=re.I)
    if re.fullmatch(r"(?:remove|clear) (?:the )?filters?|all rows|without filters?", text, re.I):
        return _edit(plan, filters=[], filter_mode="all")
    if re.fullmatch(r"overall|without grouping|ungrouped|combine (?:them|all groups)", text, re.I):
        return _edit(plan, group=None, limit=20, direction="desc")
    group = re.fullmatch(
        r"(?:(?:break (?:it |that |this )?down|breakdown|group(?:ed)?(?: it| that)?|split(?: it| that)?|"
        r"(?:that|it)) )?(?:by|per|for each)\s+(.+)", text, re.I
    )
    if group:
        name = _field(group[1], profile)
        if not name:
            raise ValueError("Name a grouping column from this dataset.")
        return _edit(plan, group=name)
    rank = re.fullmatch(r"(top|bottom|highest|lowest)(?: (\d+))?(?: groups?)?", text, re.I)
    if rank:
        if not plan.group:
            raise ValueError("Group the calculation by a column before ranking.")
        limit = int(rank[2] or 1)
        if not 1 <= limit <= 20:
            raise ValueError("Choose between 1 and 20 groups.")
        direction = "asc" if rank[1].lower() in {"bottom", "lowest"} else "desc"
        return _edit(plan, limit=limit, direction=direction)
    restriction = re.fullmatch(r"(?:only )?(?:where|when|filter by|filter to)\s+(.+)", text, re.I)
    if restriction:
        if not any(re.match(rf"{field_pattern(c.name)}(?!\w)", restriction[1], re.I) for c in profile.columns):
            raise ValueError("I can only filter this dataset. Try ‘where’ followed by a column and a value.")
        filters, mode, _ = parse_filters(restriction[1], profile)
        return _restrict(plan, filters, mode)
    category = re.sub(r"^(?:only |just |in |for |the )+", "", text, flags=re.I)
    group_value = next((v for v in state.get("previous_groups", []) if category.casefold() == v.casefold()), None)
    if plan.group and group_value and len(group_value) <= 240:
        return _restrict(plan, [Condition(column=plan.group, operator="eq", value=group_value)], "all")
    if re.fullmatch(r"(?:how many rows|row count|count rows|how many records)", text, re.I) and text != query:
        return _edit(plan, measures=[Measure(metric="rows")])
    metric = METRICS.get(re.sub(r"^(?:what is |what's )?(?:the )?", "", text, flags=re.I).lower())
    column = _field(re.sub(r"^for ", "", text, flags=re.I), profile) if text != query else None
    if text != query and (change := re.fullmatch(r"(\w+)\s+(?:of )?(.+)", text)):
        operation = METRICS.get(change[1].lower())
        if operation and (named := _field(change[2], profile)):
            metric, column = operation, named
    if metric or column:
        if not (column and metric) and (len(plan.measures) != 1 or not plan.column):
            raise ValueError("Please name both a measure and a column, such as ‘average sales’.")
        name = column or plan.column
        operation = metric or plan.metric
        if operation in {"sum", "mean", "median", "min", "max"} and not any(
            c.name == name and c.dtype == "number" for c in profile.columns
        ):
            raise ValueError("Choose a numeric column for this calculation.")
        return _edit(plan, measures=[Measure(metric=operation, column=name)])
    # A short category switch such as "And West?" can also follow a filtered scalar.
    categories = {
        f.column for f in plan.filters if f.operator == "eq"
        and any(c.name == f.column and c.dtype == "text" for c in profile.columns)
    }
    if len(categories) == 1 and category != query and re.fullmatch(r"[\w.-]{1,120}", category):
        return _restrict(plan, [Condition(column=categories.pop(), operator="eq", value=category)], "all")
    return None
