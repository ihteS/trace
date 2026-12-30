"""Choose one operation and check the model's interpretation against the question."""

import re

from app.agents.compound import compound_plan
from app.agents.follow_up import resolve
from app.agents.plan_checks import validate_proposal
from app.agents.scope import REFUSAL, UNRELATED, check_scope
from app.agents.state import InvestigationState
from app.core.config import get_settings
from app.llm import provider
from app.schemas.analytics import AnalysisPlan
from app.schemas.dataset import ProfileMetadata

DIRECT = {
    "average": "mean",
    "mean": "mean",
    "sum": "sum",
    "total": "sum",
    "minimum": "min",
    "min": "min",
    "maximum": "max",
    "max": "max",
    "missing": "missing",
    "missing values": "missing",
    "count": "count",
    "median": "median",
}
SIMPLE = re.compile(
    r"(?:(?:what is|what's|calculate|show me) (?:the )?)?"
    r"(average|mean|sum|total|minimum|min|maximum|max|missing values|missing|count|median)"
    r" (?:(?:of|in|for) )?(.+)",
    re.I,
)
UNSUPPORTED = re.compile(
    r"\b(why|predict\w*|forecast\w*|cause\w*|correlat\w*|percent\w*|ratio|trend\w*|growth|"
    r"yesterday|tomorrow|last month|last year|this year|ignore|execute|sql|python)\b|%",
    re.I,
)


def _simple(profile: ProfileMetadata, query: str) -> AnalysisPlan | None:
    """Preserve the exact, offline single-column shortcuts."""
    if re.fullmatch(r"how many rows(?: are there(?: in (?:the |this )?dataset)?)?|row count|count rows", query, re.I):
        return AnalysisPlan(metric="rows", planner="Direct")
    if re.fullmatch(r"how many columns(?: are there)?|column count|count columns", query, re.I):
        return AnalysisPlan(metric="columns", planner="Direct")
    match = SIMPLE.fullmatch(query)
    if match:
        column = next((c for c in profile.columns if c.name.casefold() == match[2].strip().casefold()), None)
        if column:
            metric = DIRECT[match[1].lower()]
            if column.dtype != "number" and metric not in {"count", "missing"}:
                raise ValueError("Choose a numeric column for this calculation.")
            return AnalysisPlan(metric=metric, column=column.name, planner="Direct")
    return None


def run(state: InvestigationState) -> InvestigationState:
    """Resolve exact shortcuts locally, otherwise ask the constrained planner."""
    query = state["question"].strip().removesuffix("?").strip()
    profile = state["profile"]
    if not query or "\x00" in query:
        raise ValueError("Please enter a question.")
    query = re.sub(r"\s+(?:and (?:show|draw|plot)(?: me)? |as |with )(?:a )?(?:bar )?chart$", "", query, flags=re.I)
    if UNRELATED.search(query):
        raise ValueError(REFUSAL)
    follow_up = resolve(query, state)
    if follow_up:
        return follow_up
    direct = _simple(profile, query)
    if direct:
        return {"plan": direct}
    without_comparisons = re.sub(r"\bor equal to\b", "", query, flags=re.I)
    if UNSUPPORTED.search(query):
        raise ValueError(REFUSAL)
    check_scope(query, profile)
    if get_settings().llm_provider == "hosted-cpu":
        normalized = re.sub(r"^(how many distinct values) are in ", r"\1 ", query, flags=re.I)
        normalized = re.sub(r"^(what is the median) value of ", r"\1 ", normalized, flags=re.I)
        if normalized != query or re.search(r"\b(by|per|highest|lowest)\b", query, re.I):
            return {"plan": compound_plan(normalized, profile)}
    if re.search(r"\b(and|or|versus|vs|between|where|plot|chart|graph)\b|,", without_comparisons, re.I):
        return {"plan": compound_plan(query, profile)}
    if not any(c.dtype == "number" for c in profile.columns) and re.search(
        r"\b(sum|total of|average|median|minimum|maximum)\b", query, re.I
    ):
        raise ValueError("This dataset has no numeric columns.")
    proposed = provider.propose(profile, query)
    return {"plan": validate_proposal(proposed, profile, query)}
