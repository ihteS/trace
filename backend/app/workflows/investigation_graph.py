"""Bounded descriptive investigation workflow."""

from langgraph.graph import END, START, StateGraph

from app.agents.state import InvestigationState
from app.workflows.nodes import question_node, reply_node, statistics_node, verification_node, visualization_node


def build_graph():
    """Compile planning, bounded computation and evidence verification."""
    graph = StateGraph(InvestigationState)
    graph.add_node("plan_question", question_node)
    graph.add_node("statistics", statistics_node)
    graph.add_node("verify", verification_node)
    graph.add_node("reply", reply_node)
    graph.add_node("chart", visualization_node)
    graph.add_edge(START, "plan_question")
    graph.add_edge("plan_question", "statistics")
    graph.add_edge("statistics", "verify")
    graph.add_edge("verify", "reply")
    graph.add_edge("reply", "chart")
    graph.add_edge("chart", END)
    return graph.compile()


investigation_graph = build_graph()
