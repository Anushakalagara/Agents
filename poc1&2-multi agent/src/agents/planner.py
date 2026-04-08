from src.graph.state import ResearchState


def planner_agent(state: ResearchState):
    query = state["query"]
    plan = (
        f"Plan for query: {query}\n"
        "1. Gather web evidence\n"
        "2. Retrieve internal context\n"
        "3. Verify overlap between sources\n"
        "4. Draft concise final answer"
    )
    return {"plan": plan}
