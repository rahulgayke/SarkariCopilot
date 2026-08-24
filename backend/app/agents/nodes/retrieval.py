from app.agents.state import CopilotState


def retrieval_agent(state: CopilotState) -> dict:
    """Interface placeholder for hybrid BM25 + Qdrant retrieval (Milestone 4)."""
    return {
        "retrieved_postings": [],
        "answer": "Job retrieval is not enabled in Milestone 1 yet.",
        "citations": [],
        "warnings": ["RAG index not built yet"],
    }
