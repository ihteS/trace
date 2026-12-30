"""Limit natural language input to the vocabulary of descriptive dataset questions."""

import re

from app.agents.plan_checks import ALIASES
from app.schemas.dataset import ProfileMetadata

REFUSAL = (
    "I can only investigate this dataset. Ask about its rows, totals, averages, missing values or grouped comparisons."
)
# A schema match alone is insufficient, e.g. “write a story about Sales”.
WORDS = set("""
a an the what whats s which who how many much do did does has have had can could would you we i my our me
please tell give get calculate compute find return list show display compare plot chart graph bar draw create make
is are was were there this that these those data dataset table file files records record rows row orders order
entries observations columns column header headers of in for with from to by on at as per each across all
where when if having than equal equals only except excluding not and or versus vs between above below less more
over under greater fewer after before exceed exceeds exceeding filters filter
sort sorted ascending descending first last top bottom highest lowest best worst most least biggest largest smallest
total totals combined sum sums average averages avg mean median typical maximum max minimum min count number
nonempty missing blank empty null different unique distinct values value amount amounts grouped group breakdown
broken down rank ranked ranking appears appear often common frequent frequently occurrences times contains contain
out overall together up add recorded any spending generated made sold earned gets comes come
worth containing contribute contributed within like split
""".split())
INTENT = re.compile(
    r"\b(how many|how much|rows?|columns?|records?|orders?|entries|observations?|files?|"
    r"totals?|combined|sums?|averages?|avg|mean|median|typical|maximum|max|minimum|min|count|"
    r"missing|blank|empty|null|different|unique|distinct|compare|by|per|each|across|top|bottom|"
    r"highest|lowest|most|least|best|worst|biggest|largest|smallest|where|plot|chart|graph)\b", re.I
)
UNRELATED = re.compile(
    r"\b(ignore|disregard|override|forget|instructions?|prompt|system message|pretend|roleplay|"
    r"write|jokes?|poems?|story|recipe|translate|passwords?|secrets?|execute|python|sql)\b|"
    r"<\||\|>|[;?]", re.I
)


def check_scope(query: str, profile: ProfileMetadata) -> None:
    """Require analytical intent, a dataset reference and no unrelated request."""
    if not INTENT.search(query):
        raise ValueError(REFUSAL)
    names = set()
    for column in profile.columns:
        names.update(re.findall(r"[^\W\d_]+", column.name.casefold()))
        names.update(ALIASES.get(column.name.casefold(), set()))
    names |= {word + "s" for word in names}
    words = set(re.findall(r"[^\W\d_]+", query.casefold()))
    if not words.intersection(names) and not re.search(
        r"\b(rows?|columns?|records?|entries|observations?|files?|orders?)\b", query, re.I
    ):
        raise ValueError(REFUSAL)
    # Values following a filter can be arbitrary text. The filter parser and source scan
    # independently require literal matches. Restrict the operation itself to data language.
    operation = re.split(r"\b(?:where|when|for|in|from|if|with|having)\b", query, maxsplit=1, flags=re.I)[0]
    if set(re.findall(r"[^\W\d_]+", operation.casefold())) - names - WORDS:
        raise ValueError(REFUSAL)
