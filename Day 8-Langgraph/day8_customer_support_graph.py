from __future__ import annotations

from typing import TypedDict, Literal, List, Dict, Any
from pprint import pprint

from langgraph.graph import StateGraph, START, END


class SupportState(TypedDict, total=False):
    user_query: str
    normalized_query: str
    intent: Literal["billing", "technical", "general"]
    route_reason: str
    handler_response: str
    final_response: str
    trace: List[str]


def append_trace(state: SupportState, message: str) -> List[str]:
    trace = list(state.get("trace", []))
    trace.append(message)
    return trace


def input_node(state: SupportState) -> Dict[str, Any]:
    query = state.get("user_query", "").strip()
    normalized = " ".join(query.lower().split())
    return {
        "user_query": query,
        "normalized_query": normalized,
        "trace": append_trace(state, f"Input node: received query '{query}'")
    }


def classify_intent_node(state: SupportState) -> Dict[str, Any]:
    query = state["normalized_query"]

    billing_keywords = {
        "bill", "billing", "refund", "invoice", "payment", "charged", "subscription", "cancel"
    }
    technical_keywords = {
        "error", "bug", "login", "password", "sso", "failed", "failure", "crash",
        "slow", "latency", "timeout", "export", "download", "issue", "not working"
    }

    billing_score = sum(1 for word in billing_keywords if word in query)
    technical_score = sum(1 for word in technical_keywords if word in query)

    if billing_score > technical_score and billing_score > 0:
        intent = "billing"
        reason = f"Billing score {billing_score} is higher than technical score {technical_score}."
    elif technical_score > billing_score and technical_score > 0:
        intent = "technical"
        reason = f"Technical score {technical_score} is higher than billing score {billing_score}."
    else:
        intent = "general"
        reason = "No strong billing or technical signal found, so routed to general."

    return {
        "intent": intent,
        "route_reason": reason,
        "trace": append_trace(state, f"Classifier node: intent='{intent}' | reason='{reason}'")
    }


def billing_handler_node(state: SupportState) -> Dict[str, Any]:
    response = (
        "Billing Support Guidance:\n"
        "1. Verify the invoice or charge ID.\n"
        "2. Check duplicate charge or failed payment history.\n"
        "3. Confirm refund eligibility and billing-cycle timing.\n"
        "4. If cancellation is requested, confirm whether it is immediate or end-of-cycle."
    )
    return {
        "handler_response": response,
        "trace": append_trace(state, "Billing handler node executed.")
    }


def technical_handler_node(state: SupportState) -> Dict[str, Any]:
    response = (
        "Technical Support Guidance:\n"
        "1. Capture the exact error message and reproduction steps.\n"
        "2. Check service health, logs, and recent deployments.\n"
        "3. If login-related, verify reset flow, SSO, token expiry, and certificate settings.\n"
        "4. If performance-related, inspect latency, timeouts, and downstream dependencies."
    )
    return {
        "handler_response": response,
        "trace": append_trace(state, "Technical handler node executed.")
    }


def general_handler_node(state: SupportState) -> Dict[str, Any]:
    response = (
        "General Support Guidance:\n"
        "1. Provide a concise product explanation.\n"
        "2. Share onboarding or help-center steps.\n"
        "3. If the query becomes specific, escalate later to billing or technical support."
    )
    return {
        "handler_response": response,
        "trace": append_trace(state, "General handler node executed.")
    }


def response_node(state: SupportState) -> Dict[str, Any]:
    final = (
        f"User Query: {state['user_query']}\n\n"
        f"Intent: {state['intent']}\n"
        f"Routing Reason: {state['route_reason']}\n\n"
        f"{state['handler_response']}"
    )
    return {
        "final_response": final,
        "trace": append_trace(state, "Response node formatted final output.")
    }


def route_from_classifier(state: SupportState) -> str:
    return state["intent"]


def build_graph():
    graph = StateGraph(SupportState)

    graph.add_node("input_node", input_node)
    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("billing_handler", billing_handler_node)
    graph.add_node("technical_handler", technical_handler_node)
    graph.add_node("general_handler", general_handler_node)
    graph.add_node("response_node", response_node)

    graph.add_edge(START, "input_node")
    graph.add_edge("input_node", "classify_intent")

    graph.add_conditional_edges(
        "classify_intent",
        route_from_classifier,
        {
            "billing": "billing_handler",
            "technical": "technical_handler",
            "general": "general_handler",
        },
    )

    graph.add_edge("billing_handler", "response_node")
    graph.add_edge("technical_handler", "response_node")
    graph.add_edge("general_handler", "response_node")
    graph.add_edge("response_node", END)

    return graph.compile()


if __name__ == "__main__":
    app = build_graph()

    result = app.invoke(
        {"user_query": "I was billed twice and want a refund for my subscription."}
    )

    print("\n=== DAY 8 GRAPH OUTPUT ===")
    pprint(result)

    print("\n=== DAY 8 MERMAID GRAPH ===")
    print(app.get_graph().draw_mermaid())