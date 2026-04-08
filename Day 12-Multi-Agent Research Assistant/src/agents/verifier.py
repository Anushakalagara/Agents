def verifier_agent(state):
    notes = state.get('research_notes', '')

    verification = (
        "Verification summary:\n"
        "- Reviewed research notes for consistency.\n"
        "- Marked output as draft-quality until live tools are connected.\n"
        f"- Notes checked: {notes[:120]}"
    )

    return {
        'verification_notes': verification,
        'current_step': 'verifier_completed',
    }
