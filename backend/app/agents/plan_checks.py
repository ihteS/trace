"""Ground candidate operations, columns, comparisons and ranking in the user's words."""

import re

from app.agents.state import Proposal
from app.core.config import get_settings
from app.data_processing.profile_upload import NUMBER
from app.llm.provider import model_id
from app.schemas.analytics import AnalysisPlan, Condition
from app.schemas.dataset import ProfileMetadata

CLARIFY = "I couldn't match that question safely. Name each measure and use ‘where’ before filters."
COMPARISONS = {
    "ge": r"at least|greater than or equal to|>=",
    "le": r"at most|less than or equal to|<=",
    "gt": r"more than|greater than|above|over|exceed(?:ing|s)?|>",
    "lt": r"less than|below|under|fewer than|<",
    "ne": r"not equal to|!=|excluding|except|not",
    "eq": r"equal to|=",
}
METRICS = {
    "mean": r"average|mean|avg",
    "median": "median|typical",
    "missing": "missing|blank|empty|null",
    "unique": "unique|distinct|different",
    "sum": "sum|total|combined",
}
ALIASES = {"sales": {"sell", "sold"}, "revenue": {"earn", "earned"}, "price": {"cost"}}


def _tokens(text: str) -> set[str]:
    return {word.removesuffix("s") for word in re.findall(r"[^\W_]+", text.casefold())}


def _mentioned(column: str, query: str) -> bool:
    tokens = _tokens(query)
    names = _tokens(column)
    return (bool(names) and names <= tokens) or bool(ALIASES.get(column.casefold(), set()) & tokens)


def _filter(p: Proposal, fields: dict[str, str], query: str, numbers: list[str]) -> Condition | None:
    comparison = next(
        (op for op, pattern in COMPARISONS.items() if re.search(rf"(?<!\w)(?:{pattern})(?![a-z])", query, re.I)), None
    )
    symbol = re.search(r">=|<=|!=|=|>|<", query)
    if symbol:
        comparison = {">=": "ge", "<=": "le", "!=": "ne", "=": "eq", ">": "gt", "<": "lt"}[symbol[0]]
    value = p.value.strip()
    name = p.filter_column
    # Resolve a bare category only when the schema leaves one possible text field.
    category = re.fullmatch(r"how much .+? in (?:the )?([\w.-]+(?: [\w.-]+)?)", query, re.I)
    if get_settings().llm_provider == "hosted-cpu" and not comparison and len(numbers) == 1 and category and (
        category[1].casefold() not in {
            "total", "all", "dataset", "data", "file", "table", "all rows",
        } and not any(_mentioned(key, category[1]) for key in fields)
    ):
        candidates = [key for key, dtype in fields.items() if dtype == "text"]
        if len(candidates) != 1:
            raise ValueError("Name the category column explicitly, such as ‘where Region is West’.")
        name, value = candidates[0], category[1]
    if comparison in {"gt", "ge", "lt", "le"}:
        if len(numbers) != 1:
            raise ValueError("Name the numeric column to compare with the threshold.")
        name = numbers[0]
        match = re.search(rf"(?:{COMPARISONS[comparison]})\s*\$?(-?\d+(?:\.\d+)?)\b(?![.,]\d)", query, re.I)
        if not match:
            raise ValueError("Use a numeric threshold such as ‘above 100’.")
        value = match[1]
    if not name or not value or not re.search(rf"(?<!\w){re.escape(value)}(?!\w)", query, re.I):
        tail = re.search(r"\b(?:in|for|from)\s+(?:the |this )?(.+)$", query, re.I)
        unverified = (
            tail
            and not any(_mentioned(key, tail[1]) for key in fields)
            and tail[1].lower()
            not in {
                "data",
                "dataset",
                "file",
                "table",
                "total",
                "all rows",
            }
        )
        if comparison or unverified or re.search(r"\b(where|when|only|excluding|except)\b", query, re.I):
            raise ValueError("I couldn't verify the filter. Try ‘where Region is West’ or ‘Sales above 100’.")
        return None
    if name not in fields or (fields[name] == "number" and not NUMBER.fullmatch(value)):
        raise ValueError(CLARIFY)
    if value.casefold() in {key.casefold() for key in fields}:
        raise ValueError("Please specify a literal filter value.")
    return Condition(column=name, operator=comparison or "eq", value=value)


def validate_proposal(p: Proposal, profile: ProfileMetadata, query: str) -> AnalysisPlan:
    """Reject unsupported interpretations and correct explicit ranking and numeric cues."""
    fields = {col.name: col.dtype for col in profile.columns}
    if p.metric == "unsupported" or any(name and name not in fields for name in (p.column, p.group, p.filter_column)):
        raise ValueError(CLARIFY)
    mentioned = [name for name in fields if _mentioned(name, query)]
    numbers = [name for name in mentioned if fields[name] == "number"]
    condition = _filter(p, fields, query, numbers)
    ranking_query = re.sub(r"\bat (least|most)\b", "", query, flags=re.I)
    ranking = re.search(
        r"\b(top|bottom|highest|lowest|most|least|fewest|largest|biggest|smallest|best|worst)\b", ranking_query, re.I
    )
    breakdown = re.search(r"\b(by|each|per|across|compare|breakdown|grouped)\b", query, re.I)
    group = (p.group or None) if breakdown or ranking else None
    if group and ((condition and group == condition.column) or (not breakdown and group in numbers)):
        group = None
    candidates = [name for name in mentioned if name not in numbers and (not condition or name != condition.column)]
    if len(candidates) == 1 and (ranking or breakdown) and (numbers or not condition):
        group = candidates[0]
    if (group and group not in mentioned) or (breakdown and not group):
        raise ValueError("Please specify which column to group the results by.")
    metric, column = p.metric, p.column or None
    explicit = next((key for key, words in METRICS.items() if re.search(rf"\b({words})\b", query, re.I)), None)
    if explicit in {"unique", "missing"} and len(mentioned) == 1 and not breakdown:
        metric, column, group = explicit, mentioned[0], None
    elif explicit and explicit != "sum":
        metric = explicit
    elif group and not numbers and ranking:
        if not re.search(r"\b(appear\w*|frequent\w*|common|often|rows?|records?|orders?|occurrences?)\b", query, re.I):
            raise ValueError("Specify the numeric column to rank, or ask which group appears most often.")
        metric = "rows"
    elif re.search(r"\bhow many\b|\bnumber of (rows|records|orders|files)\b", query, re.I):
        metric = "rows"
    elif numbers and (
        explicit == "sum" or (ranking and group) or re.match(r"how much did we (sell|earn)\b", query, re.I)
    ):
        metric = "sum"
    elif len(numbers) == 1 and group and not explicit and breakdown and not re.search(r"\bcount\b", query, re.I):
        metric = "sum"
    elif ranking and not group and numbers:
        metric = "min" if ranking[1].lower() in {"bottom", "lowest", "least", "fewest", "smallest", "worst"} else "max"
    if metric in {"rows", "columns"}:
        column = None
        if metric == "columns" and (condition or group or "column" not in query.lower()):
            raise ValueError(CLARIFY)
        if (
            metric == "rows"
            and not condition
            and not group
            and not re.search(r"\b(rows?|records?|entries|observations?|files?|orders?)\b", query, re.I)
        ):
            raise ValueError(CLARIFY)
    else:
        if metric in {"mean", "min", "max", "median", "sum"}:
            if len(numbers) == 1:
                column = numbers[0]
            if fields.get(column) != "number":
                raise ValueError("Name a numeric column for this calculation.")
        if column not in mentioned:
            raise ValueError(CLARIFY)
    used = {column, group, condition.column if condition else None}
    if any(name not in used for name in mentioned) or (column and column == group):
        raise ValueError("The question has multiple possible interpretations. Specify one measure and one grouping.")
    count = re.search(r"\b(?:top|bottom|first)\s+(\d+)\b", query, re.I)
    limit = int(count[1]) if count else 20
    if not 1 <= limit <= 20:
        raise ValueError("Choose between 1 and 20 results.")
    ascending = re.search(r"\b(lowest|bottom|least|fewest|smallest|worst|ascending)\b", ranking_query, re.I)
    return AnalysisPlan(
        metric=metric,
        column=column,
        group=group,
        condition=condition,
        planner=model_id(),
        limit=limit,
        direction="asc" if ascending else "desc",
    )
