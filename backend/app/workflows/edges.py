"""Future conditional routing policy."""
from app.agents.state import InvestigationState


def next_step(state: InvestigationState) -> str:
    """Stop if validation failed; otherwise workflow policy is pending."""
    return "end" if state.get("validation_errors") else "profile"
