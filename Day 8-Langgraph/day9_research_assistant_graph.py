from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict, Literal, List, Dict, Any
from pprint import pprint


from langgraph.graph import StateGraph, START, END


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
KB_PATH = DATA_DIR / "company_kb.json"
WEB_PATH = DATA_DIR / "web_corpus.json"
STATE_SAVE_PATH = BASE_DIR / "research_state.json"
EXECUTION_LOG_PATH = BASE_DIR / "research_execution_log.txt"


class ResearchState(TypedDict, total=False):
    original_query: str
    normalized_query: str
    classified_intent: Literal["web", "rag", "hybrid"]
    query_quality: Literal["low", "medium", "high"]
    web_results: List[Dict[str, Any]]
    rag_results: List[Dict[str, Any]]
    final_response: str
    execution_log: List[str]


def load_json(path: Path) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def tokenize(text: str) -> set[str]:
    chars = []
    for ch in text.lower():
        chars.append(ch if ch.isalnum() or ch.isspace() else " ")
    return {tok for tok in "".join(chars).split() if tok}


def overlap_score(query: str, content: str) -> int:
    return len(tokenize(query) & tokenize(content))


def append_log(state: ResearchState, message: str) -> List[str]:
    logs = list(state.get("execution_log", []))
    logs.append(message)
    return logs


def save_state_to_json(state: ResearchState, path: Path = STATE_SAVE_PATH) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def load_state_from_json(path: Path = STATE_SAVE_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_execution_log(state: ResearchState, path: Path = EXECUTION_LOG_PATH) -> None:
    logs = state.get("execution_log", [])
    with open(path, "w", encoding="utf-8") as f:
        for i, line in enumerate(logs, start=1):
            f.write(f"{i}. {line}\n")


def input_node(state: ResearchState) -> Dict[str, Any]:
    original = state.get("original_query", "").strip()
    normalized = " ".join(original.lower().split())
    return {
        "original_query": original,
        "normalized_query": normalized,
        "execution_log": append_log(state, f"Input node initialized state for query: {original}")
    }


def intent_classifier_node(state: ResearchState) -> Dict[str, Any]:
    query = state["normalized_query"]

    web_signals = {"latest", "recent", "current", "today", "news", "industry", "web"}
    rag_signals = {"company", "internal", "policy", "runbook", "platform", "billing", "invoice", "login"}
    hybrid_signals = {"compare", "combined", "combine", "synthesize", "research"}

    web_hits = sum(1 for word in web_signals if word in query)
    rag_hits = sum(1 for word in rag_signals if word in query)
    hybrid_hits = sum(1 for word in hybrid_signals if word in query)

    if hybrid_hits > 0 or (web_hits > 0 and rag_hits > 0):
        intent = "hybrid"
    elif web_hits > rag_hits:
        intent = "web"
    else:
        intent = "rag"

    token_count = len(query.split())
    if token_count <= 3:
        quality = "low"
    elif token_count <= 8:
        quality = "medium"
    else:
        quality = "high"

    return {
        "classified_intent": intent,
        "query_quality": quality,
        "execution_log": append_log(
            state,
            f"Intent classifier set intent='{intent}' and query_quality='{quality}'."
        )
    }


def web_search_node(state: ResearchState) -> Dict[str, Any]:
    corpus = load_json(WEB_PATH)
    query = state["normalized_query"]

    scored = []
    for item in corpus:
        score = overlap_score(query, item["title"] + " " + item["content"])
        if score > 0:
            scored.append({
                "title": item["title"],
                "source": item["source"],
                "content": item["content"],
                "score": score
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    results = scored[:3]

    return {
        "web_results": results,
        "execution_log": append_log(
            state,
            f"Web search node appended {len(results)} result(s)."
        )
    }


def rag_search_node(state: ResearchState) -> Dict[str, Any]:
    kb = load_json(KB_PATH)
    query = state["normalized_query"]

    scored = []
    for item in kb:
        score = overlap_score(query, item["title"] + " " + item["category"] + " " + item["content"])
        if score > 0:
            scored.append({
                "id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "content": item["content"],
                "score": score
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    results = scored[:3]

    return {
        "rag_results": results,
        "execution_log": append_log(
            state,
            f"RAG node appended {len(results)} result(s)."
        )
    }


def route_after_classifier(state: ResearchState) -> str:
    return state["classified_intent"]


def route_after_web(state: ResearchState) -> str:
    if state["classified_intent"] == "hybrid":
        return "rag_after_web"

    web_results = state.get("web_results", [])
    if not web_results:
        return "synthesizer"

    return "synthesizer" if web_results[0]["score"] >= 3 else "rag_after_web"


def route_after_rag(state: ResearchState) -> str:
    if state["classified_intent"] == "hybrid":
        return "synthesizer"

    rag_results = state.get("rag_results", [])
    if not rag_results:
        return "web_after_rag"

    return "synthesizer" if rag_results[0]["score"] >= 3 else "web_after_rag"


def synthesizer_node(state: ResearchState) -> Dict[str, Any]:
    rag_results = state.get("rag_results", [])
    web_results = state.get("web_results", [])

    lines = []
    lines.append(f"Query: {state['original_query']}")
    lines.append(f"Intent: {state['classified_intent']}")
    lines.append(f"Query quality: {state['query_quality']}")
    lines.append("")

    if rag_results:
        lines.append("Knowledge Base Findings:")
        for i, item in enumerate(rag_results, start=1):
            lines.append(f"{i}. {item['title']} [{item['category']}] - score={item['score']}")
            lines.append(f"   {item['content']}")
        lines.append("")

    if web_results:
        lines.append("Web Findings:")
        for i, item in enumerate(web_results, start=1):
            lines.append(f"{i}. {item['title']} [{item['source']}] - score={item['score']}")
            lines.append(f"   {item['content']}")
        lines.append("")

    if rag_results and web_results:
        summary = "Final synthesized response: Combined internal KB evidence with web-style evidence."
    elif rag_results:
        summary = "Final synthesized response: Based mainly on internal KB evidence."
    elif web_results:
        summary = "Final synthesized response: Based mainly on web-style evidence."
    else:
        summary = "Final synthesized response: No strong evidence found. Query should be expanded."

    lines.append(summary)

    return {
        "final_response": "\n".join(lines),
        "execution_log": append_log(state, "Synthesizer node created final response.")
    }


def persist_state_node(state: ResearchState) -> Dict[str, Any]:
    updated_logs = append_log(state, "Persist node saved graph state and execution log.")
    temp_state = dict(state)
    temp_state["execution_log"] = updated_logs

    save_state_to_json(temp_state)
    write_execution_log(temp_state)

    return {
        "execution_log": updated_logs
    }


def build_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("input_node", input_node)
    graph.add_node("intent_classifier", intent_classifier_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("rag_search", rag_search_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("persist_state", persist_state_node)

    graph.add_edge(START, "input_node")
    graph.add_edge("input_node", "intent_classifier")

    graph.add_conditional_edges(
        "intent_classifier",
        route_after_classifier,
        {
            "web": "web_search",
            "rag": "rag_search",
            "hybrid": "web_search"
        }
    )

    graph.add_conditional_edges(
        "web_search",
        route_after_web,
        {
            "synthesizer": "synthesizer",
            "rag_after_web": "rag_search"
        }
    )

    graph.add_conditional_edges(
        "rag_search",
        route_after_rag,
        {
            "synthesizer": "synthesizer",
            "web_after_rag": "web_search"
        }
    )

    graph.add_edge("synthesizer", "persist_state")
    graph.add_edge("persist_state", END)

    return graph.compile()


if __name__ == "__main__":
    app = build_graph()

    sample = {
        "original_query": "Compare our internal login troubleshooting guidance with recent authentication outage patterns."
    }

    result = app.invoke(sample)

    print("\n=== DAY 9 FINAL OUTPUT ===")
    pprint(result)

    print("\n=== DAY 9 MERMAID GRAPH ===")
    print(app.get_graph().draw_mermaid())

    print("\n=== DAY 9 SAVED STATE ===")
    pprint(load_state_from_json())