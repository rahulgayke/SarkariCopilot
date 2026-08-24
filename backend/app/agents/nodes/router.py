from app.agents.state import CopilotState


def route_query(state: CopilotState) -> dict:
    """Milestone-1 routing stub; replace with an LLM classifier/tool router in Milestone 6."""
    query = state.get("query", "").lower()
    if any(token in query for token in ("eligible", "eligibility", "can i apply", "am i eligible")):
        intent = "eligibility"
    elif any(token in query for token in ("job", "vacancy", "posting", "openings", "recruitment")):
        intent = "job_search"
    else:
        intent = "general"
    return {"intent": intent}
