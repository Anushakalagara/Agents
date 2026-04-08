from src.graph.state import ResearchState


def verifier_agent(state: ResearchState):
    verified = []
    for item in state["research"]:
        verified.append({**item, "verified": True})
    return {"verified": verified}
