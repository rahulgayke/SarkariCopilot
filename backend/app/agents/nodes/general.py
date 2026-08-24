from app.agents.state import CopilotState


def general_agent(state: CopilotState) -> dict:
    return {
        "answer": (
            "SarkariCopilot foundation is running. Job ingestion, RAG retrieval, and eligibility "
            "reasoning are added in the next milestones."
        ),
        "citations": [],
    }
