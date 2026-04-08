from __future__ import annotations
import json
import time
from pathlib import Path
from pprint import pprint
from typing import TypedDict, List, Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
KB_PATH = DATA_DIR / "company_kb.json"
WEB_PATH = DATA_DIR / "web_corpus.json"
STATE_SAVE_PATH = BASE_DIR / "day11_multi_agent_state.json"
class MultiAgentState(TypedDict, total=False):
    # Input
    topic: str
    # Planner outputs
    outline: Dict[str, Any]
    research_questions: List[str]

    # Researcher outputs
    web_findings: List[Dict[str, Any]]
    rag_findings: List[Dict[str, Any]]
    research_findings: List[Dict[str, Any]]

    # Writer outputs
    draft: str
    final_article: str

    # Validation
    planner_valid: bool
    planner_feedback: str
    researcher_valid: bool
    researcher_feedback: str
    writer_valid: bool
    writer_feedback: str

    # Agent coordination
    current_agent: Literal["planner", "researcher", "writer", "done"]
    handoff_log: List[str]

    # Metrics / state
    start_time: float
    end_time: float
    latency_seconds: float
    execution_log: List[str]


def load_json(path: Path) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state_to_json(state: MultiAgentState, path: Path = STATE_SAVE_PATH) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def load_state_from_json(path: Path = STATE_SAVE_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_log(state: MultiAgentState, message: str) -> List[str]:
    logs = list(state.get("execution_log", []))
    logs.append(message)
    return logs


def append_handoff(state: MultiAgentState, message: str) -> List[str]:
    logs = list(state.get("handoff_log", []))
    logs.append(message)
    return logs


def tokenize(text: str) -> set[str]:
    cleaned = []
    for ch in text.lower():
        cleaned.append(ch if ch.isalnum() or ch.isspace() else " ")
    return {tok for tok in "".join(cleaned).split() if tok}


def overlap_score(query: str, content: str) -> int:
    q = tokenize(query)
    c = tokenize(content)
    return len(q & c)


# -----------------------------
# Node 1: Input / Init
# -----------------------------
def input_node(state: MultiAgentState) -> Dict[str, Any]:
    topic = state.get("topic", "").strip()
    now = time.time()
    return {
        "topic": topic,
        "current_agent": "planner",
        "start_time": now,
        "handoff_log": append_handoff(state, f"Workflow started for topic: {topic}"),
        "execution_log": append_log(state, f"Initialized shared state for topic: {topic}")
    }


# -----------------------------
# Node 2: Planner Agent
# -----------------------------
def planner_agent_node(state: MultiAgentState) -> Dict[str, Any]:
    topic = state["topic"]

    outline = {
        "title": f"Understanding {topic}",
        "sections": [
            "Introduction",
            "Core Concepts",
            "Practical Use Cases",
            "Challenges and Considerations",
            "Conclusion"
        ]
    }

    research_questions = [
        f"What are the core concepts behind {topic}?",
        f"What practical use cases are associated with {topic}?",
        f"What challenges, limitations, or best practices matter for {topic}?",
    ]

    return {
        "outline": outline,
        "research_questions": research_questions,
        "current_agent": "planner",
        "execution_log": append_log(state, "Planner Agent created outline and research questions.")
    }


# -----------------------------
# Node 3: Planner Validation
# -----------------------------
def planner_validation_node(state: MultiAgentState) -> Dict[str, Any]:
    outline = state.get("outline", {})
    questions = state.get("research_questions", [])

    valid = True
    feedback_parts = []

    if not outline or "sections" not in outline or len(outline["sections"]) < 4:
        valid = False
        feedback_parts.append("Outline is missing or too weak.")

    if len(questions) < 3:
        valid = False
        feedback_parts.append("Research questions are insufficient.")

    if valid:
        feedback = "Planner output is valid and ready for researcher handoff."
    else:
        feedback = " ".join(feedback_parts)

    return {
        "planner_valid": valid,
        "planner_feedback": feedback,
        "handoff_log": append_handoff(
            state,
            f"Planner -> Researcher handoff validation: valid={valid}. {feedback}"
        ),
        "execution_log": append_log(state, f"Planner validation completed. valid={valid}")
    }


# -----------------------------
# Node 4: Researcher Agent
# Uses mock web search + mock RAG
# -----------------------------
def researcher_agent_node(state: MultiAgentState) -> Dict[str, Any]:
    topic = state["topic"]
    questions = state.get("research_questions", [])

    web_corpus = load_json(WEB_PATH)
    kb_corpus = load_json(KB_PATH)

    web_findings: List[Dict[str, Any]] = []
    rag_findings: List[Dict[str, Any]] = []

    for question in questions:
        for item in web_corpus:
            score = overlap_score(question + " " + topic, item["title"] + " " + item["content"])
            if score > 0:
                web_findings.append(
                    {
                        "question": question,
                        "source_type": "web",
                        "title": item["title"],
                        "source": item["source"],
                        "content": item["content"],
                        "score": score
                    }
                )

        for item in kb_corpus:
            score = overlap_score(
                question + " " + topic,
                item["title"] + " " + item["content"] + " " + item["category"]
            )
            if score > 0:
                rag_findings.append(
                    {
                        "question": question,
                        "source_type": "rag",
                        "title": item["title"],
                        "source": item["id"],
                        "content": item["content"],
                        "score": score
                    }
                )

    web_findings.sort(key=lambda x: x["score"], reverse=True)
    rag_findings.sort(key=lambda x: x["score"], reverse=True)

    web_findings = web_findings[:5]
    rag_findings = rag_findings[:5]

    combined = web_findings + rag_findings
    combined.sort(key=lambda x: x["score"], reverse=True)

    return {
        "web_findings": web_findings,
        "rag_findings": rag_findings,
        "research_findings": combined,
        "current_agent": "researcher",
        "execution_log": append_log(
            state,
            f"Researcher Agent gathered {len(web_findings)} web findings and {len(rag_findings)} rag findings."
        )
    }


# -----------------------------
# Node 5: Researcher Validation
# -----------------------------
def researcher_validation_node(state: MultiAgentState) -> Dict[str, Any]:
    findings = state.get("research_findings", [])
    valid = True
    feedback_parts = []

    if len(findings) < 3:
        valid = False
        feedback_parts.append("Too few research findings collected.")

    has_web = any(item["source_type"] == "web" for item in findings)
    has_rag = any(item["source_type"] == "rag" for item in findings)

    if not has_web:
        feedback_parts.append("No web evidence found.")
    if not has_rag:
        feedback_parts.append("No internal knowledge evidence found.")

    if valid and has_web and has_rag:
        feedback = "Researcher output is valid and balanced across web and RAG."
    else:
        if not feedback_parts:
            feedback_parts.append("Researcher output is usable but not fully balanced.")
        feedback = " ".join(feedback_parts)

    return {
        "researcher_valid": valid,
        "researcher_feedback": feedback,
        "handoff_log": append_handoff(
            state,
            f"Researcher -> Writer handoff validation: valid={valid}. {feedback}"
        ),
        "execution_log": append_log(state, f"Researcher validation completed. valid={valid}")
    }


# -----------------------------
# Node 6: Writer Agent
# -----------------------------
def writer_agent_node(state: MultiAgentState) -> Dict[str, Any]:
    topic = state["topic"]
    outline = state.get("outline", {})
    findings = state.get("research_findings", [])

    title = outline.get("title", f"Article on {topic}")
    sections = outline.get("sections", [])

    grouped_points = []
    for item in findings[:6]:
        grouped_points.append(
            f"- {item['title']}: {item['content']}"
        )

    article_parts = [
        f"# {title}",
        "",
        "## Introduction",
        f"{topic} is an important topic that benefits from a structured understanding of concepts, evidence, and practical implications.",
        "",
    ]

    for section in sections[1:]:
        article_parts.append(f"## {section}")
        if section == "Core Concepts":
            article_parts.append(
                f"{topic} can be understood through a combination of foundational ideas, system behavior, and evidence-backed reasoning."
            )
        elif section == "Practical Use Cases":
            article_parts.append(
                f"{topic} can be applied in real systems where structured planning, evidence gathering, and controlled execution matter."
            )
        elif section == "Challenges and Considerations":
            article_parts.append(
                "Key challenges include maintaining quality, validating evidence, and preventing weak intermediate outputs from propagating downstream."
            )
        elif section == "Conclusion":
            article_parts.append(
                f"In summary, {topic} is best approached through clear planning, grounded research, and coherent synthesis."
            )
        article_parts.append("")

    article_parts.append("## Research Evidence Used")
    article_parts.extend(grouped_points if grouped_points else ["- No strong evidence was available."])

    draft = "\n".join(article_parts)

    return {
        "draft": draft,
        "current_agent": "writer",
        "execution_log": append_log(state, "Writer Agent produced the article draft.")
    }


# -----------------------------
# Node 7: Writer Validation
# -----------------------------
def writer_validation_node(state: MultiAgentState) -> Dict[str, Any]:
    draft = state.get("draft", "")
    outline = state.get("outline", {})

    valid = True
    feedback_parts = []

    if len(draft.strip()) < 400:
        valid = False
        feedback_parts.append("Draft is too short.")

    if outline.get("title", "") not in draft:
        valid = False
        feedback_parts.append("Draft does not include the planned title.")

    if "## Research Evidence Used" not in draft:
        valid = False
        feedback_parts.append("Draft is missing evidence section.")

    if valid:
        feedback = "Writer output is valid and ready as final article."
    else:
        feedback = " ".join(feedback_parts)

    return {
        "writer_valid": valid,
        "writer_feedback": feedback,
        "handoff_log": append_handoff(
            state,
            f"Writer -> Final output validation: valid={valid}. {feedback}"
        ),
        "execution_log": append_log(state, f"Writer validation completed. valid={valid}")
    }


# -----------------------------
# Node 8: Finalizer
# -----------------------------
def finalize_node(state: MultiAgentState) -> Dict[str, Any]:
    end_time = time.time()
    start_time = state.get("start_time", end_time)
    latency = round(end_time - start_time, 4)

    article = state.get("draft", "")
    final_article = (
        article
        + "\n\n---\n"
        + "## Pipeline Summary\n"
        + f"- Planner valid: {state.get('planner_valid')}\n"
        + f"- Researcher valid: {state.get('researcher_valid')}\n"
        + f"- Writer valid: {state.get('writer_valid')}\n"
        + f"- Total latency: {latency} seconds\n"
    )

    return {
        "final_article": final_article,
        "current_agent": "done",
        "end_time": end_time,
        "latency_seconds": latency,
        "execution_log": append_log(state, f"Finalizer completed. End-to-end latency={latency}s")
    }


# -----------------------------
# Node 9: Persist state
# -----------------------------
def persist_state_node(state: MultiAgentState) -> Dict[str, Any]:
    temp_state = dict(state)
    temp_state["execution_log"] = append_log(state, "Persisted Day 11 multi-agent state to JSON.")
    save_state_to_json(temp_state)
    return {"execution_log": temp_state["execution_log"]}


# -----------------------------
# Routing helpers
# -----------------------------
def route_after_planner_validation(state: MultiAgentState) -> str:
    return "researcher" if state.get("planner_valid", False) else "end"

def route_after_researcher_validation(state: MultiAgentState) -> str:
    return "writer" if state.get("researcher_valid", False) else "end"

def route_after_writer_validation(state: MultiAgentState) -> str:
    return "finalize" if state.get("writer_valid", False) else "end"


# -----------------------------
# Graph builder
# -----------------------------
def build_graph():
    graph = StateGraph(MultiAgentState)

    graph.add_node("input_node", input_node)
    graph.add_node("planner_agent", planner_agent_node)
    graph.add_node("planner_validation", planner_validation_node)
    graph.add_node("researcher_agent", researcher_agent_node)
    graph.add_node("researcher_validation", researcher_validation_node)
    graph.add_node("writer_agent", writer_agent_node)
    graph.add_node("writer_validation", writer_validation_node)
    graph.add_node("finalize", finalize_node)
    graph.add_node("persist_state", persist_state_node)

    graph.add_edge(START, "input_node")
    graph.add_edge("input_node", "planner_agent")
    graph.add_edge("planner_agent", "planner_validation")

    graph.add_conditional_edges(
        "planner_validation",
        route_after_planner_validation,
        {
            "researcher": "researcher_agent",
            "end": "persist_state",
        }
    )

    graph.add_edge("researcher_agent", "researcher_validation")

    graph.add_conditional_edges(
        "researcher_validation",
        route_after_researcher_validation,
        {
            "writer": "writer_agent",
            "end": "persist_state",
        }
    )

    graph.add_edge("writer_agent", "writer_validation")

    graph.add_conditional_edges(
        "writer_validation",
        route_after_writer_validation,
        {
            "finalize": "finalize",
            "end": "persist_state",
        }
    )

    graph.add_edge("finalize", "persist_state")
    graph.add_edge("persist_state", END)

    return graph.compile()


if __name__ == "__main__":
    app = build_graph()

    sample_input = {
        "topic": "AI content creation workflows for internal platforms"
    }
    result = app.invoke(sample_input)
    print("\n=== FINAL OUTPUT ===")
    pprint(result)
    print("\n=== SAVED STATE ===")
    pprint(load_state_from_json())