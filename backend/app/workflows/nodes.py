"""Investigation graph nodes."""

from app.agents import question_agent, reply_agent, statistics_agent, verification_agent, visualization_agent
from app.agents.state import InvestigationState


def question_node(state: InvestigationState) -> InvestigationState:
    """Select and validate one operation."""
    return question_agent.run(state)


def statistics_node(state: InvestigationState) -> InvestigationState:
    """Read one verified source and calculate the selected statistic."""
    return statistics_agent.run(state)


def verification_node(state: InvestigationState) -> InvestigationState:
    """Derive the final claim from numerical evidence."""
    return verification_agent.run(state)


def reply_node(state: InvestigationState) -> InvestigationState:
    """Compose a response using only verified data."""
    return reply_agent.run(state)


def visualization_node(state: InvestigationState) -> InvestigationState:
    """Select charts for the verified results."""
    return visualization_agent.run(state)
