from app.agents.state import CopilotState


def critic_agent(state: CopilotState) -> dict:
    """Safety gate skeleton: later blocks unsupported eligibility claims and missing citations."""
    warnings = list(state.get("warnings", []))
    answer = state.get("answer", "")
    if "eligible" in answer.lower() and not state.get("citations"):
        warnings.append("Eligibility-like claim has no source citation")
    return {"warnings": warnings}
