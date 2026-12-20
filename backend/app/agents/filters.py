"""Validate explicit and model-resolved filter clauses before opening the data file."""

import re
from datetime import date

from app.data_processing.profile_upload import NUMBER
from app.llm import provider
from app.schemas.analytics import Condition
from app.schemas.dataset import ProfileMetadata

OPS = {
    "ge": r">=|≥|at least|no less than|greater than or equal to",
    "le": r"<=|≤|at most|no more than|less than or equal to",
    "ne": r"!=|<>|≠|(?:is )?not(?: equal to)?|excluding|except",
    "gt": r">|above|over|greater than|more than|after|exceeds?",
    "lt": r"<|below|under|less than|fewer than|before",
    "eq": r"==|=|equal to|equals?|is|are|was|were|in",
}
OPERATOR = re.compile(
    r"^(?:" + "|".join(f"(?P<{key}>{pattern})" for key, pattern in OPS.items()) + r")(?:(?<![a-z])|(?=\s|$))\s*",
    re.I,
)
BOUND = r"(?:\d{4}-\d{2}-\d{2}|[+-]?(?:\d+(?:\.\d*)?|\.\d+))"
RANGE = re.compile(rf"\bbetween\s+({BOUND})\s+and\s+({BOUND})(?=\s|$)", re.I)


def field_pattern(name: str) -> str:
    """Match named columns literally, accepting spaces in place of underscores."""
    return r"[\s_]+".join(re.escape(word) for word in re.split(r"[\s_]+", name))


def _parse_one(text: str, profile: ProfileMetadata, prior: str | None) -> tuple[Condition, bool]:
    model_used = False
    fields = {c.name: c.dtype for c in profile.columns}
    name = None
    for key in sorted(fields, key=len, reverse=True):
        if match := re.match(rf"{field_pattern(key)}(?!\w)", text, re.I):
            name = key
            text = text[match.end() :].strip()
            break
    text = re.sub(
        r"^(?:is|are|was|were)\s+(?=above|below|over|under|at |greater |less |more |before|after|[><])",
        "",
        text,
        flags=re.I,
    )
    op = OPERATOR.match(text)
    if op:
        if name is None and prior is None:
            raise ValueError("Specify the column for each comparison.")
        name = name or prior
        value = text[op.end() :].strip()
        operator = op.lastgroup
    elif name:
        value, operator = text, "eq"
    elif prior and not re.search(r"\s|[=<>]", text):
        name, value, operator = prior, text, "eq"
    else:
        # Implicit values like "in the West" need a column from the local language model.
        if re.search(r"([<>=!]|\b(?:is|was|are|above|below|over|under)\b)", text, re.I):
            raise ValueError("I couldn't find that filter column. Check its name in the profile.")
        model_used = True
        proposal = provider.propose(profile, f"How many rows are in {text}?")
        name, value, operator = proposal.filter_column, proposal.value, "eq"
        if (
            proposal.metric == "unsupported"
            or name not in fields
            or re.sub(r"^(?:the |in |from )+", "", text, flags=re.I).casefold() != value.casefold()
        ):
            raise ValueError("Name the filter column explicitly, such as ‘Region is West’.")
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    if not name or not value or len(value) > 240 or re.search(r"[=<>]", value):
        raise ValueError("Specify a single literal value for each filter.")
    if fields[name] == "number":
        value = value.removeprefix("$")
        if not NUMBER.fullmatch(value):
            raise ValueError(f"Use a numeric filter value for {name}.")
    elif operator not in {"eq", "ne"}:
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"Use equality for {name}, or compare dates in YYYY-MM-DD format.") from exc
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Use YYYY-MM-DD for dates.")
    return Condition(column=name, operator=operator, value=value), model_used


def parse_filters(text: str, profile: ProfileMetadata) -> tuple[list[Condition], str, bool]:
    """Accept one unambiguous conjunction or disjunction with inclusive ranges."""
    if not text:
        return [], "all", False
    for match in re.finditer(r"""(?<!\w)(?:"[^"]*"|'[^']*')""", text):
        if re.search(r"\band\b|\bor\b|,", match[0], re.I):
            raise ValueError("Quoted filter values containing AND, OR or a comma are not supported.")
    text = RANGE.sub(r">= \1 and <= \2", text)
    text = re.sub(r"\bgreater than or equal to\b", ">=", text, flags=re.I)
    text = re.sub(r"\bless than or equal to\b", "<=", text, flags=re.I)
    if re.search(r"\bbetween\b|[()]", text, re.I):
        raise ValueError("Use a numeric range or a list of filters without parentheses.")
    parts = re.split(r"\s*(\band\b|\bor\b|,)\s*", text, flags=re.I)
    joins = {("any" if word.lower() == "or" else "all") for word in parts[1::2]}
    if len(joins) > 1:
        raise ValueError("Use either AND or OR throughout one question. Mixed conditions are ambiguous.")
    clauses = parts[::2]
    if len(clauses) > 8 or any(not part.strip() for part in clauses):
        raise ValueError("Include between one and eight complete filters.")
    filters: list[Condition] = []
    used_model = False
    for part in clauses:
        parsed, inferred = _parse_one(part.strip(), profile, filters[-1].column if filters else None)
        filters.append(parsed)
        used_model |= inferred
    return filters, joins.pop() if joins else "all", used_model
