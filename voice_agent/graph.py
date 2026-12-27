"""The LangGraph graph: three agents, shared state, conditional routes and a human handoff.

One run of the graph = one phone call. A last run with mode="fill_waiting_list" fills the free slots.
"""

from langgraph.graph import END, START, StateGraph

from voice_agent import mongo_db
from voice_agent.agents.calling import calling_agent, route_after_calling
from voice_agent.agents.decision import decision_agent, fill_waiting_list
from voice_agent.agents.detail import answer_question, detail_agent, route_after_answer, route_after_detail
from voice_agent.state import CallState


def human_handoff(state: CallState) -> dict:
    """Open a case with what the human needs to know before calling back."""
    decision, details = state["decision"], state.get("details") or {}
    return {"human_case": {
        "status": "open",
        "priority": decision["priority"],
        "call_back_within": "15 minutes" if decision["priority"] == "urgent" else "today",
        "why": decision["reason"],
        "problem": details.get("problem"),
        "landmark": details.get("landmark"),
        "open_questions": [f["question"] for f in state.get("faq", []) if not f["found"]],
    }}


def save_call(state: CallState) -> None:
    mongo_db.save_call(state)


def save_fills(state: CallState) -> None:
    mongo_db.save_waiting_list_decisions(state["fills"])


def build_graph():
    graph = StateGraph(CallState)
    for node in (calling_agent, detail_agent, answer_question, decision_agent, human_handoff, save_call,
                 fill_waiting_list, save_fills):
        graph.add_node(node.__name__, node)

    graph.add_conditional_edges(START, lambda s: s["mode"],
                                {"call": "calling_agent", "fill_waiting_list": "fill_waiting_list"})
    graph.add_conditional_edges("calling_agent", route_after_calling,
                                ["calling_agent", "detail_agent", "decision_agent"])
    graph.add_conditional_edges("detail_agent", route_after_detail,
                                ["detail_agent", "answer_question", "decision_agent"])
    graph.add_conditional_edges("answer_question", route_after_answer, ["detail_agent", "decision_agent"])
    graph.add_conditional_edges("decision_agent",
                                lambda s: "human_handoff" if s["decision"]["needs_human"] else "save_call",
                                ["human_handoff", "save_call"])
    graph.add_edge("human_handoff", "save_call")
    graph.add_edge("save_call", END)
    graph.add_edge("fill_waiting_list", "save_fills")
    graph.add_edge("save_fills", END)
    return graph.compile()
