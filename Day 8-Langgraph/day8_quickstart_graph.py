from __future__ import annotations

from typing import TypedDict, Dict, Any
from pprint import pprint

from langgraph.graph import StateGraph, START, END


class QuickstartState(TypedDict, total=False):
    user_input: str
    normalized_input: str
    word_count: int
    response: str


def normalize_node(state: QuickstartState) -> Dict[str, Any]:
    text = state.get("user_input", "").strip()
    return {
        "normalized_input": " ".join(text.lower().split())
    }


def custom_analysis_node(state: QuickstartState) -> Dict[str, Any]:
    normalized = state.get("normalized_input", "")
    return {
        "word_count": len(normalized.split())
    }


def response_node(state: QuickstartState) -> Dict[str, Any]:
    text = state.get("normalized_input", "")
    count = state.get("word_count", 0)
    return {
        "response": f"Normalized input: '{text}' | Word count: {count}"
    }


def build_quickstart_graph():
    graph = StateGraph(QuickstartState)

    graph.add_node("normalize", normalize_node)
    graph.add_node("custom_analysis", custom_analysis_node)
    graph.add_node("respond", response_node)

    graph.add_edge(START, "normalize")
    graph.add_edge("normalize", "custom_analysis")
    graph.add_edge("custom_analysis", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


if __name__ == "__main__":
    app = build_quickstart_graph()
    result = app.invoke({"user_input": "  LangGraph is powerful for stateful workflows   "})

    print("\n=== QUICKSTART OUTPUT ===")
    pprint(result)

    print("\n=== MERMAID GRAPH ===")
    print(app.get_graph().draw_mermaid())