from src.graph.state import ResearchState
from src.tools.tools import rag_search_tool, web_search_tool


def researcher_agent(state: ResearchState):
    query = state["query"]
    research = web_search_tool(query) + rag_search_tool(query)
    return {"research": research}
