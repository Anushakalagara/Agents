def researcher_agent(state):
    query = state.get('user_query', '')
    plan = state.get('plan', '')

    notes = (
        f"Research notes for: {query}\n"
        f"Following plan: {plan or 'No plan provided'}\n"
        "Collected supporting information from available sources."
    )

    return {
        'research_notes': notes,
        'current_step': 'researcher_completed',
    }
