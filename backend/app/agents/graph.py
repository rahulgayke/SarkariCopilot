from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.agents.nodes.critic import critic_agent
from app.agents.nodes.eligibility import eligibility_agent
from app.agents.nodes.general import general_agent
from app.agents.nodes.retrieval import retrieval_agent
from app.agents.nodes.router import route_query
from app.agents.state import CopilotState


def choose_specialist(state: CopilotState) -> Literal["retrieval", "eligibility", "general"]:
    return {
        "job_search": "retrieval",
        "eligibility": "eligibility",
        "general": "general",
    }[state["intent"]]


def build_copilot_graph():
    builder = StateGraph(CopilotState)
    builder.add_node("router", route_query)
    builder.add_node("retrieval", retrieval_agent)
    builder.add_node("eligibility", eligibility_agent)
    builder.add_node("general", general_agent)
    builder.add_node("critic", critic_agent)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        choose_specialist,
        {
            "retrieval": "retrieval",
            "eligibility": "eligibility",
            "general": "general",
        },
    )
    builder.add_edge("retrieval", "critic")
    builder.add_edge("eligibility", "critic")
    builder.add_edge("general", "critic")
    builder.add_edge("critic", END)
    return builder.compile()


copilot_graph = build_copilot_graph()
