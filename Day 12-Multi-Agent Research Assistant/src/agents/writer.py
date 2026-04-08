def writer_agent(state):
    query = state.get('user_query', '')
    plan = state.get('plan', '')
    notes = state.get('research_notes', '')
    verification = state.get('verification_notes', '')

    final_answer = (
        f"Query: {query}\n\n"
        f"Plan:\n{plan}\n\n"
        f"Research Notes:\n{notes}\n\n"
        f"Verification:\n{verification}\n"
    )

    return {
        'final_answer': final_answer,
        'current_step': 'writer_completed',
    }
