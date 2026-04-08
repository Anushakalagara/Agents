from typing import TypedDict


class ResearchState(TypedDict, total=False):
    user_query: str
    plan: str
    research_notes: str
    verification_notes: str
    final_answer: str
    current_step: str
