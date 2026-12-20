"""Calculate answers from the validated source records."""

from app.agents.state import InvestigationState
from app.analytics.descriptive import calculate


def run(state: InvestigationState) -> InvestigationState:
    """Produce numerical evidence using only the checked plan."""
    return calculate(state)
