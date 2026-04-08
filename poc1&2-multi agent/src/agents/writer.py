from src.graph.state import ResearchState
from src.tools.tools import format_citations


def writer_agent(state: ResearchState):
    findings = [f"- {item['content']}" for item in state["verified"]]
    answer = (
        f"Research summary for: {state['query']}\n\n"
        f"Execution plan:\n{state['plan']}\n\n"
        "Verified findings:\n" + "\n".join(findings)
    )
    citations = format_citations(state["verified"])
    return {"answer": answer, "citations": citations}
