from typing import Literal, TypedDict


Intent = Literal["job_search", "eligibility", "general"]


class CopilotState(TypedDict, total=False):
    user_id: str
    query: str
    intent: Intent
    retrieved_postings: list[dict]
    eligibility_results: list[dict]
    answer: str
    citations: list[str]
    warnings: list[str]
