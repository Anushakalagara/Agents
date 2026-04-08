from __future__ import annotations

import json
import time
from pathlib import Path
from pprint import pprint
from typing import TypedDict, Literal, List, Dict, Any

from langgraph.graph import StateGraph, START, END


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
KB_PATH = DATA_DIR / "company_kb.json"
WEB_PATH = DATA_DIR / "web_corpus.json"
STATE_SAVE_PATH = BASE_DIR / "day10_state.json"


class AdvancedResearchState(TypedDict, total=False):
    # Core inputs
    original_query: str
    normalized_query: str

    # Routing + research state
    classified_intent: Literal["web", "rag", "hybrid"]
    query_quality: Literal["low", "medium", "high"]
    web_results: List[Dict[str, Any]]
    rag_results: List[Dict[str, Any]]

    # Drafting + critique loop
    draft_response: str
    final_response: str
    critique_score: int
    critique_feedback: str
    revision_feedback: str
    loop_count: int
    max_loops: int

    # Error handling state
    last_failed_node: str
    error_message: str
    error_history: List[Dict[str, Any]]
    retry_attempts: int
    fallback_used: bool
    used_cached_response: bool
    recovered_from_error: bool

    # Simulated failure controls for testing
    simulate_web_failure: bool
    simulate_rag_failure: bool
    fail_web_attempts_remaining: int
    fail_rag_attempts_remaining: int

    # Human-in-the-loop
    approval_required: bool
    approval_request: Dict[str, Any]
    approval_status: Literal["pending", "approved", "rejected", "not_required"]
    approval_log: List[str]

    # Logging / persistence
    execution_log: List[str]


def load_json(path: Path) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state_to_json(state: AdvancedResearchState, path: Path = STATE_SAVE_PATH) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def load_state_from_json(path: Path = STATE_SAVE_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_log(state: AdvancedResearchState, message: str) -> List[str]:
    logs = list(state.get("execution_log", []))
    logs.append(message)
    return logs


def append_approval_log(state: AdvancedResearchState, message: str) -> List[str]:
    logs = list(state.get("approval_log", []))
    logs.append(message)
    return logs


def append_error_history(
    state: AdvancedResearchState,
    node_name: str,
    attempt: int,
    message: str
) -> List[Dict[str, Any]]:
    history = list(state.get("error_history", []))
    history.append(
        {
            "node": node_name,
            "attempt": attempt,
            "message": message,
        }
    )
    return history


def tokenize(text: str) -> set[str]:
    cleaned = []
    for ch in text.lower():
        cleaned.append(ch if ch.isalnum() or ch.isspace() else " ")
    return {token for token in "".join(cleaned).split() if token}


def overlap_score(query: str, content: str) -> int:
    q = tokenize(query)
    c = tokenize(content)
    return len(q & c)


def get_cached_fallback(node_name: str, query: str) -> List[Dict[str, Any]]:
    if node_name == "web_search":
        return [
            {
                "title": "Cached Web Fallback",
                "source": "cached_default",
                "content": (
                    f"No live web-style evidence was available for query: '{query}'. "
                    "Use generic external best practices: normalize the query, verify latest signals, "
                    "and confirm any current incident assumptions before acting."
                ),
                "score": 1,
            }
        ]
    if node_name == "rag_search":
        return [
            {
                "id": "cached_kb_default",
                "title": "Cached Internal Fallback",
                "category": "general",
                "content": (
                    f"No internal KB match was available for query: '{query}'. "
                    "Use standard internal workflow: identify system owner, review runbook, "
                    "confirm logs/metrics, and document next actions."
                ),
                "score": 1,
            }
        ]
    return []


def raw_web_search(state: AdvancedResearchState) -> List[Dict[str, Any]]:
    if state.get("simulate_web_failure", False):
        remaining = state.get("fail_web_attempts_remaining", 0)
        if remaining > 0:
            raise RuntimeError(f"Simulated web search failure. Remaining planned failures: {remaining}")

    corpus = load_json(WEB_PATH)
    query = state["normalized_query"]

    scored = []
    for item in corpus:
        score = overlap_score(query, item["content"] + " " + item["title"])
        if score > 0:
            scored.append(
                {
                    "title": item["title"],
                    "source": item["source"],
                    "content": item["content"],
                    "score": score,
                }
            )

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:3]


def raw_rag_search(state: AdvancedResearchState) -> List[Dict[str, Any]]:
    if state.get("simulate_rag_failure", False):
        remaining = state.get("fail_rag_attempts_remaining", 0)
        if remaining > 0:
            raise RuntimeError(f"Simulated RAG search failure. Remaining planned failures: {remaining}")

    kb = load_json(KB_PATH)
    query = state["normalized_query"]

    scored = []
    for item in kb:
        score = overlap_score(
            query,
            item["content"] + " " + item["title"] + " " + item["category"]
        )
        if score > 0:
            scored.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "category": item["category"],
                    "content": item["content"],
                    "score": score,
                }
            )

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:3]


def input_node(state: AdvancedResearchState) -> Dict[str, Any]:
    original = state.get("original_query", "").strip()
    normalized = " ".join(original.lower().split())

    return {
        "original_query": original,
        "normalized_query": normalized,
        "loop_count": state.get("loop_count", 0),
        "max_loops": state.get("max_loops", 3),
        "web_results": list(state.get("web_results", [])),
        "rag_results": list(state.get("rag_results", [])),
        "error_history": list(state.get("error_history", [])),
        "approval_log": list(state.get("approval_log", [])),
        "execution_log": append_log(state, f"Initialized graph for query: {original}"),
        "fallback_used": False,
        "used_cached_response": False,
        "recovered_from_error": False,
    }


def intent_classifier_node(state: AdvancedResearchState) -> Dict[str, Any]:
    query = state["normalized_query"]

    web_signals = {"latest", "recent", "current", "today", "news", "industry", "web"}
    rag_signals = {"company", "internal", "policy", "runbook", "platform", "billing", "invoice", "login"}
    hybrid_signals = {"compare", "combined", "synthesize", "research"}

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
            f"Intent classified as '{intent}' with query quality '{quality}'."
        ),
    }


def web_search_node(state: AdvancedResearchState) -> Dict[str, Any]:
    try:
        results = raw_web_search(state)
        return {
            "web_results": results,
            "last_failed_node": "",
            "error_message": "",
            "execution_log": append_log(
                state,
                f"Web search succeeded with {len(results)} result(s)."
            ),
        }
    except Exception as e:
        updated = {
            "last_failed_node": "web_search",
            "error_message": str(e),
            "execution_log": append_log(
                state,
                f"Web search failed on initial attempt: {e}"
            ),
        }
        if state.get("simulate_web_failure", False) and state.get("fail_web_attempts_remaining", 0) > 0:
            updated["fail_web_attempts_remaining"] = state["fail_web_attempts_remaining"] - 1
        return updated


def rag_search_node(state: AdvancedResearchState) -> Dict[str, Any]:
    try:
        results = raw_rag_search(state)
        return {
            "rag_results": results,
            "last_failed_node": "",
            "error_message": "",
            "execution_log": append_log(
                state,
                f"RAG search succeeded with {len(results)} result(s)."
            ),
        }
    except Exception as e:
        updated = {
            "last_failed_node": "rag_search",
            "error_message": str(e),
            "execution_log": append_log(
                state,
                f"RAG search failed on initial attempt: {e}"
            ),
        }
        if state.get("simulate_rag_failure", False) and state.get("fail_rag_attempts_remaining", 0) > 0:
            updated["fail_rag_attempts_remaining"] = state["fail_rag_attempts_remaining"] - 1
        return updated


def error_handler_node(state: AdvancedResearchState) -> Dict[str, Any]:
    node_name = state.get("last_failed_node", "")
    if not node_name:
        return {
            "execution_log": append_log(state, "Error handler reached but no active failure was present.")
        }

    max_attempts = 3
    delay = 0.5

    logs = list(state.get("execution_log", []))
    history = list(state.get("error_history", []))
    updated: Dict[str, Any] = {
        "recovered_from_error": False,
        "retry_attempts": 0,
    }

    for attempt in range(1, max_attempts + 1):
        try:
            if node_name == "web_search":
                if state.get("simulate_web_failure", False) and state.get("fail_web_attempts_remaining", 0) > 0:
                    updated["fail_web_attempts_remaining"] = state["fail_web_attempts_remaining"] - 1
                    raise RuntimeError(
                        f"Simulated web retry failure. Remaining planned failures: "
                        f"{updated['fail_web_attempts_remaining']}"
                    )
                results = raw_web_search({**state, **updated})
                logs.append(f"Error handler recovered web_search on retry attempt {attempt}.")
                updated.update(
                    {
                        "web_results": results,
                        "recovered_from_error": True,
                        "retry_attempts": attempt,
                        "last_failed_node": "",
                        "error_message": "",
                    }
                )
                break

            if node_name == "rag_search":
                if state.get("simulate_rag_failure", False) and state.get("fail_rag_attempts_remaining", 0) > 0:
                    updated["fail_rag_attempts_remaining"] = state["fail_rag_attempts_remaining"] - 1
                    raise RuntimeError(
                        f"Simulated rag retry failure. Remaining planned failures: "
                        f"{updated['fail_rag_attempts_remaining']}"
                    )
                results = raw_rag_search({**state, **updated})
                logs.append(f"Error handler recovered rag_search on retry attempt {attempt}.")
                updated.update(
                    {
                        "rag_results": results,
                        "recovered_from_error": True,
                        "retry_attempts": attempt,
                        "last_failed_node": "",
                        "error_message": "",
                    }
                )
                break

        except Exception as e:
            history.append(
                {
                    "node": node_name,
                    "attempt": attempt,
                    "message": str(e),
                }
            )
            logs.append(f"Retry {attempt} failed for {node_name}: {e}")
            updated["retry_attempts"] = attempt
            if attempt < max_attempts:
                time.sleep(delay)
                delay *= 2

    if not updated.get("recovered_from_error", False):
        logs.append(f"All retries failed for {node_name}. Falling back to cached/default response.")
        updated["fallback_used"] = True
        updated["used_cached_response"] = True

        if node_name == "web_search":
            updated["web_results"] = get_cached_fallback("web_search", state["original_query"])
        elif node_name == "rag_search":
            updated["rag_results"] = get_cached_fallback("rag_search", state["original_query"])

    updated["error_history"] = history
    updated["execution_log"] = logs
    return updated


def synthesizer_node(state: AdvancedResearchState) -> Dict[str, Any]:
    web_results = state.get("web_results", [])
    rag_results = state.get("rag_results", [])
    revision_feedback = state.get("revision_feedback", "")

    lines = []
    lines.append(f"Query: {state['original_query']}")
    lines.append(f"Intent: {state['classified_intent']}")
    lines.append(f"Query quality: {state['query_quality']}")
    lines.append(f"Loop count: {state.get('loop_count', 0)}")
    lines.append("")

    if rag_results:
        lines.append("Knowledge Base Findings:")
        for idx, item in enumerate(rag_results, start=1):
            lines.append(f"{idx}. {item['title']} - score={item['score']}")
            lines.append(f"   {item['content']}")
        lines.append("")

    if web_results:
        lines.append("Web Findings:")
        for idx, item in enumerate(web_results, start=1):
            lines.append(f"{idx}. {item['title']} - score={item['score']}")
            lines.append(f"   {item['content']}")
        lines.append("")

    summary = []
    if rag_results and web_results:
        summary.append(
            "Combined both internal knowledge and external-style evidence to create the answer."
        )
    elif rag_results:
        summary.append(
            "Built the answer mainly from internal knowledge base results."
        )
    elif web_results:
        summary.append(
            "Built the answer mainly from web-style research results."
        )
    else:
        summary.append(
            "No evidence was available, so the answer remains low-confidence."
        )

    if state.get("fallback_used", False):
        summary.append(
            "One of the search paths used cached fallback data after repeated failures."
        )

    if revision_feedback:
        summary.append(f"Revision applied from critique: {revision_feedback}")

    lines.append("Synthesis Summary:")
    for item in summary:
        lines.append(f"- {item}")

    draft = "\n".join(lines)

    return {
        "draft_response": draft,
        "execution_log": append_log(state, "Synthesizer generated draft response."),
    }


def critique_node(state: AdvancedResearchState) -> Dict[str, Any]:
    web_results = state.get("web_results", [])
    rag_results = state.get("rag_results", [])
    loop_count = state.get("loop_count", 0)

    score = 4
    feedback_parts = []

    if rag_results and web_results:
        score = 8
        feedback_parts.append("Good evidence coverage from both sources.")
    elif rag_results or web_results:
        score = 6
        feedback_parts.append("Only one evidence channel is strong; improve balance or clarity.")
    else:
        score = 4
        feedback_parts.append("No solid evidence was found; answer is weak.")

    if state.get("query_quality") == "high" and not (rag_results and web_results):
        score = min(score, 6)
        feedback_parts.append("Query is complex; stronger synthesis or broader retrieval is needed.")

    if state.get("fallback_used", False):
        score = min(score, 6)
        feedback_parts.append("Fallback content reduced confidence.")

    if loop_count >= 1 and (rag_results or web_results):
        score += 1
        feedback_parts.append("Revision loop improved clarity.")
    if score > 10:
        score = 10

    if score < 7:
        feedback_parts.append(
            "Revise the draft by explicitly stating evidence limits, improving synthesis wording, and clarifying uncertainty."
        )
    else:
        feedback_parts.append("Response quality is acceptable for approval.")

    feedback = " ".join(feedback_parts)

    return {
        "critique_score": score,
        "critique_feedback": feedback,
        "execution_log": append_log(
            state,
            f"Critique scored the draft as {score}/10. Feedback: {feedback}"
        ),
    }


def revision_node(state: AdvancedResearchState) -> Dict[str, Any]:
    next_loop = state.get("loop_count", 0) + 1
    feedback = state.get("critique_feedback", "")

    revision_feedback = (
        "Make the answer clearer, mention uncertainty explicitly, and produce a stronger final synthesis. "
        f"Critique guidance: {feedback}"
    )

    return {
        "loop_count": next_loop,
        "revision_feedback": revision_feedback,
        "execution_log": append_log(
            state,
            f"Revision node triggered. Loop count increased to {next_loop}."
        ),
    }


def approval_node(state: AdvancedResearchState) -> Dict[str, Any]:
    query = state["normalized_query"]
    approval_required = any(
        token in query
        for token in ["email", "send", "customer", "stakeholder", "publish"]
    ) or state.get("critique_score", 0) < 8

    if not approval_required:
        return {
            "approval_required": False,
            "approval_status": "not_required",
            "approval_log": append_approval_log(state, "Approval not required."),
            "execution_log": append_log(state, "Approval node skipped manual review requirement."),
        }

    request_payload = {
        "query": state["original_query"],
        "critique_score": state.get("critique_score"),
        "loop_count": state.get("loop_count"),
        "draft_preview": state.get("draft_response", "")[:250],
    }

    approval_logs = append_approval_log(
        state,
        f"Pending approval logged with payload: {request_payload}"
    )

    time.sleep(1)

    approval_logs.append("Stubbed HITL decision: auto-approved after 1 second delay.")

    return {
        "approval_required": True,
        "approval_request": request_payload,
        "approval_status": "approved",
        "approval_log": approval_logs,
        "execution_log": append_log(
            state,
            "Approval node completed with stubbed auto-approval."
        ),
    }


def finalize_node(state: AdvancedResearchState) -> Dict[str, Any]:
    lines = []
    lines.append(state.get("draft_response", ""))
    lines.append("")
    lines.append("Approval Status:")
    lines.append(f"- {state.get('approval_status', 'not_required')}")
    lines.append("")
    lines.append("Critique:")
    lines.append(f"- Score: {state.get('critique_score', 0)}/10")
    lines.append(f"- Feedback: {state.get('critique_feedback', '')}")
    lines.append("")
    lines.append("Reliability Notes:")
    lines.append(f"- Recovered from error: {state.get('recovered_from_error', False)}")
    lines.append(f"- Fallback used: {state.get('fallback_used', False)}")
    lines.append(f"- Cached response used: {state.get('used_cached_response', False)}")
    lines.append(f"- Retry attempts: {state.get('retry_attempts', 0)}")

    final_text = "\n".join(lines)

    return {
        "final_response": final_text,
        "execution_log": append_log(state, "Finalize node produced final response."),
    }


def persist_state_node(state: AdvancedResearchState) -> Dict[str, Any]:
    temp_state = dict(state)
    temp_state["execution_log"] = append_log(state, "Persisted Day 10 state to JSON.")
    save_state_to_json(temp_state)
    return {"execution_log": temp_state["execution_log"]}


def route_after_classifier(state: AdvancedResearchState) -> str:
    return state["classified_intent"]


def route_after_web(state: AdvancedResearchState) -> str:
    if state.get("last_failed_node") == "web_search":
        return "error_handler"

    if state["classified_intent"] == "hybrid":
        return "rag_search"

    if not state.get("web_results"):
        return "synthesizer"

    top_score = state["web_results"][0]["score"]
    if top_score >= 3:
        return "synthesizer"
    return "rag_search"


def route_after_rag(state: AdvancedResearchState) -> str:
    if state.get("last_failed_node") == "rag_search":
        return "error_handler"

    if state["classified_intent"] == "hybrid":
        return "synthesizer"

    if not state.get("rag_results"):
        return "synthesizer"

    top_score = state["rag_results"][0]["score"]
    if top_score >= 3:
        return "synthesizer"
    return "web_search"


def route_after_error_handler(state: AdvancedResearchState) -> str:
    original_failure = state.get("last_failed_node", "")
    recovered = state.get("recovered_from_error", False)

    # if recovered, continue from where the graph would naturally go
    if recovered:
        if state.get("web_results") and not state.get("rag_results") and state["classified_intent"] == "hybrid":
            return "rag_search"
        return "synthesizer"

    # if not recovered, continue with whatever evidence is available
    if original_failure == "web_search" and state["classified_intent"] == "hybrid" and not state.get("rag_results"):
        return "rag_search"
    return "synthesizer"


def route_after_critique(state: AdvancedResearchState) -> str:
    score = state.get("critique_score", 0)
    loop_count = state.get("loop_count", 0)
    max_loops = state.get("max_loops", 3)

    if score < 7 and loop_count < max_loops:
        return "revision"
    return "approval"


def build_graph():
    graph = StateGraph(AdvancedResearchState)

    graph.add_node("input_node", input_node)
    graph.add_node("intent_classifier", intent_classifier_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("rag_search", rag_search_node)
    graph.add_node("error_handler", error_handler_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("critique", critique_node)
    graph.add_node("revision", revision_node)
    graph.add_node("approval", approval_node)
    graph.add_node("finalize", finalize_node)
    graph.add_node("persist_state", persist_state_node)

    graph.add_edge(START, "input_node")
    graph.add_edge("input_node", "intent_classifier")

    graph.add_conditional_edges(
        "intent_classifier",
        route_after_classifier,
        {
            "web": "web_search",
            "rag": "rag_search",
            "hybrid": "web_search",
        },
    )

    graph.add_conditional_edges(
        "web_search",
        route_after_web,
        {
            "error_handler": "error_handler",
            "rag_search": "rag_search",
            "synthesizer": "synthesizer",
        },
    )

    graph.add_conditional_edges(
        "rag_search",
        route_after_rag,
        {
            "error_handler": "error_handler",
            "web_search": "web_search",
            "synthesizer": "synthesizer",
        },
    )

    graph.add_conditional_edges(
        "error_handler",
        route_after_error_handler,
        {
            "rag_search": "rag_search",
            "synthesizer": "synthesizer",
        },
    )

    graph.add_edge("synthesizer", "critique")

    graph.add_conditional_edges(
        "critique",
        route_after_critique,
        {
            "revision": "revision",
            "approval": "approval",
        },
    )

    graph.add_edge("revision", "synthesizer")
    graph.add_edge("approval", "finalize")
    graph.add_edge("finalize", "persist_state")
    graph.add_edge("persist_state", END)

    return graph.compile()


if __name__ == "__main__":
    app = build_graph()

    sample_input = {
        "original_query": "Compare our internal login troubleshooting guidance with recent authentication outage patterns and draft a stakeholder update email.",
        "simulate_web_failure": False,
        "simulate_rag_failure": False,
        "fail_web_attempts_remaining": 0,
        "fail_rag_attempts_remaining": 0,
        "max_loops": 3,
    }

    result = app.invoke(sample_input)

    print("\n=== FINAL OUTPUT ===")
    pprint(result)

    print("\n=== SAVED STATE ===")
    pprint(load_state_from_json())