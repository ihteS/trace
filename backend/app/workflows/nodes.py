"""Graph node entry points; analysis nodes are not implemented."""
from app.agents.state import InvestigationState
from app.agents import profiler_agent

def profile_node(state: InvestigationState) -> InvestigationState:
    """Call the profiling agent when implemented."""
    return profiler_agent.run(state)
