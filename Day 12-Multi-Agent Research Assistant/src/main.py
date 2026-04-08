from pathlib import Path
import sys

from langgraph.graph import StateGraph, START, END

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.graph.state import ResearchState
from src.agents.planner import planner_agent
from src.agents.researcher import researcher_agent
from src.agents.verifier import verifier_agent
from src.agents.writer import writer_agent


def build_graph():
    builder = StateGraph(ResearchState)

    builder.add_node("planner", planner_agent)
    builder.add_node("researcher", researcher_agent)
    builder.add_node("verifier", verifier_agent)
    builder.add_node("writer", writer_agent)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "researcher")
    builder.add_edge("researcher", "verifier")
    builder.add_edge("verifier", "writer")
    builder.add_edge("writer", END)

    return builder.compile()


if __name__ == "__main__":
    graph = build_graph()
    result = graph.invoke({'user_query': 'What are the latest AI research trends?', 'current_step': 'start'})
    print(result.get('final_answer', result))
