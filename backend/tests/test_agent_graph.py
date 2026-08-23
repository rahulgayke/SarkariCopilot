from app.agents.graph import copilot_graph


def test_graph_routes_eligibility_question() -> None:
    result = copilot_graph.invoke({"query": "Am I eligible for this job?", "user_id": "test-user"})
    assert result["intent"] == "eligibility"
    assert result["eligibility_results"] == []
    assert "not enabled" in result["answer"].lower()
