from app.agents.state import CopilotState


def eligibility_agent(state: CopilotState) -> dict:
    """Interface placeholder for deterministic rules + LLM explanation (Milestone 5)."""
    return {
        "eligibility_results": [],
        "answer": "Eligibility evaluation is not enabled in Milestone 1 yet.",
        "citations": [],
        "warnings": ["Eligibility rules engine not built yet"],
    }
