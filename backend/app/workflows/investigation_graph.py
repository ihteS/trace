"""Initial LangGraph topology; invocation currently raises explicitly."""
from langgraph.graph import END, START, StateGraph

from app.agents.state import InvestigationState
from app.workflows.nodes import profile_node


def build_graph():
    """Build a graph with a single unimplemented profile node."""
    graph = StateGraph(InvestigationState)
    graph.add_node("profile", profile_node)
    graph.add_edge(START, "profile")
    graph.add_edge("profile", END)
    return graph.compile()
