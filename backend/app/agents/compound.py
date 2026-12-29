"""Decompose multi-part questions while preserving metric order and filter scope."""

import re

from app.agents.filters import field_pattern, parse_filters
from app.agents.plan_checks import validate_proposal
from app.llm import provider
from app.schemas.analytics import AnalysisPlan, Measure
from app.schemas.dataset import ProfileMetadata

MEASURES = {
    "unique": r"(?:count of |number of |how many )?(?:unique|distinct|different)(?: values?)?",
    "missing": r"(?:count of |number of |how many )?(?:missing|blank|null)(?: values?)?",
    "rows": r"(?:(?:how many|number of|count of|total|count) )?(?:rows?|records?|orders?|files?)(?: count)?",
    "mean": r"average|mean|avg",
    "median": r"median|typical",
    "sum": r"total|sum|combined",
    "min": r"minimum|min",
    "max": r"maximum|max",
    "count": r"count|nonempty count|number",
}
JOIN = re.compile(r"\s*,\s*(?:and\s+)?|\s+(?:and|vs\.?|versus|with)\s+", re.I)
LEAD = re.compile(
    r"^(?:(?:please|can you|could you|show me|tell me|what is|what are|what's|give me|calculate|"
    r"compare|plot|chart|graph|show|display|find|the|a chart of|a bar chart of|a breakdown of)\s+)+",
    re.I,
)
INTRO = re.compile(r"\s+(?:where|when|with|for|in|from|having|have|had|if)\s+", re.I)


def _group(query: str, profile: ProfileMetadata) -> tuple[str, str | None, int, str]:
    query = LEAD.sub("", query)
    fields = sorted((c.name for c in profile.columns), key=len, reverse=True)
    limit, direction = 20, "desc"
    for field in fields:
        term = field_pattern(field)
        winner = re.match(
            rf"^(?:which|what) {term}s? (?:has|have|had) (?:the )?(highest|lowest|most|least) ", query, re.I
        )
        if winner:
            direction = "asc" if winner[1].lower() in {"lowest", "least"} else "desc"
            return query[winner.end() :], field, limit, direction
        ranked = re.match(rf"^(?:show (?:me )?(?:the )?)?(top|bottom)\s+(\d+)\s+{term}s?\s+by\s+", query, re.I)
        if ranked:
            limit = int(ranked[2])
            if not 1 <= limit <= 20:
                raise ValueError("Choose between 1 and 20 results.")
            direction = "asc" if ranked[1].lower() == "bottom" else "desc"
            return query[ranked.end() :], field, limit, direction
        match = re.search(
            rf"\b(?:grouped by|by|per|for each|across|broken down by)\s+(?:the )?{term}s?(?=\s|,|$)", query, re.I
        )
        if match:
            return (query[: match.start()] + " " + query[match.end() :]).strip(" ,"), field, limit, direction
    return query, None, limit, direction


def _sections(query: str, profile: ProfileMetadata) -> tuple[str, str]:
    query = re.sub(r"\bfor (?:orders|files|rows|records) (?:where|with|that have)\b", "where", query, flags=re.I)
    # A bounded count such as "how many sales are over 5 and under 20" filters the measured column.
    for column in profile.columns:
        count = re.match(
            rf"^how many ({field_pattern(column.name)})\s+(?:(?:are|were|is|was)\s+)?"
            r"(?=over|under|above|below|between|at |greater |less |more |[<>])",
            query,
            re.I,
        )
        if count:
            return "row count", f"{count[1]} {query[count.end() :]}"
    prefix = re.match(
        r"^(?:for|where|when|if)\s+(.+?)(?:,\s*|\s+(?=compare |show |calculate |what |how ))(.+)$", query, re.I
    )
    if prefix:
        return prefix[2], prefix[1]
    intro = INTRO.search(query)
    if intro:
        restrictions = re.sub(r"\s+where\s+", " and ", query[intro.end() :], flags=re.I)
        return query[: intro.start()].rstrip(" ,"), restrictions.strip()
    return query, ""


def _parts(clause: str, fields: dict[str, str]) -> tuple[str | None, str | None]:
    clause = LEAD.sub("", clause).strip()
    for key in sorted(fields, key=len, reverse=True):
        if re.fullmatch(field_pattern(key), clause, re.I):
            return None, key
    for metric, pattern in MEASURES.items():
        match = re.match(rf"^(?:{pattern})(?:\s+(?:of |in |for )?(?:the )?|$)", clause, re.I)
        if match:
            rest = clause[match.end() :].strip()
            if not rest or (metric == "rows" and rest.lower() in {"are there", "do we have"}):
                return metric, None
            for key in fields:
                if re.fullmatch(field_pattern(key), rest, re.I):
                    return metric, key
    return None, None


def _measures(text: str, profile: ProfileMetadata) -> tuple[list[Measure], bool]:
    clauses = JOIN.split(LEAD.sub("", text.strip()))
    if not 1 <= len(clauses) <= 4 or any(not item.strip() for item in clauses):
        raise ValueError("Compare one to four measures, naming each column.")
    types = {c.name: c.dtype for c in profile.columns}
    parsed = [_parts(item, types) for item in clauses]
    model_used = False
    result: list[Measure] = []
    for i, (metric, column) in enumerate(parsed):
        if not metric and not column:
            # Ask the local model about only this subquestion. Never drop a filter or grouping it adds.
            part = clauses[i]
            plan = validate_proposal(provider.propose(profile, part), profile, part)
            if plan.group or plan.filters or plan.metric == "columns":
                raise ValueError("Place the group and filters after the measures.")
            metric, column = plan.metric, plan.column
            model_used = True
        if metric != "rows" and column is None:
            nearby = [name for _, name in parsed[i + 1 :] if name]
            column = nearby[0] if nearby else (result[-1].column if result else None)
        if metric is None:
            metric = result[-1].metric if result and result[-1].metric != "rows" else "sum"
        if metric == "rows" and column:
            raise ValueError("Use row count without a column.")
        if metric != "rows" and column not in types:
            raise ValueError("Name a column for each metric.")
        if metric in {"sum", "mean", "median", "min", "max"} and types.get(column) != "number":
            raise ValueError(f"Choose a numeric column instead of {column}.")
        item = Measure(metric=metric, column=column)
        if item in result:
            raise ValueError("Choose distinct measures for comparison.")
        result.append(item)
    return result, model_used


def compound_plan(query: str, profile: ProfileMetadata) -> AnalysisPlan:
    """Build a bounded plan from metric clauses, a shared grouping and shared conditions."""
    body, group, limit, direction = _group(query, profile)
    text, restrictions = _sections(body, profile)
    # Two named groups are alternatives, even in “compare sales in East and West by region”.
    pair = re.fullmatch(r"([\w.-]+)\s+(and|vs\.?|versus|or)\s+([\w.-]+)", restrictions, re.I)
    paired = pair and re.search(r"\b(?:in|for)\s+", body, re.I) and not re.search(r"\bwhere\b", body, re.I)
    if paired and pair:
        if group:
            restrictions = f"{group} = {pair[1]} or {group} = {pair[3]}"
        else:
            restrictions = f"{pair[1]} or {pair[3]}"
    filters, mode, filter_model = parse_filters(restrictions, profile)
    if paired and not group and mode == "any":
        group = filters[0].column
    measures, model_used = _measures(text, profile)
    if any(measure.column == group and group for measure in measures):
        raise ValueError("Choose a grouping column different from the measured column.")
    return AnalysisPlan(
        measures=measures,
        filters=filters,
        filter_mode=mode,
        group=group,
        limit=limit,
        direction=direction,
        planner=provider.model_id() if model_used or filter_model else "Structured",
    )
