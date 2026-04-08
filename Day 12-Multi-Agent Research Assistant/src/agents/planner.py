def planner_agent(state):
    """
    Break user query into a structured research plan.
    """
    query = state["user_query"]

    plan = (
        f"Research plan for query: {query}\n"
        "1. Search web sources\n"
        "2. Retrieve internal knowledge\n"
        "3. Verify source consistency\n"
        "4. Draft final response\n"
        "5. Create bibliography"
    )

    return {
        "plan": plan,
        "current_step": "planner_completed"
    }