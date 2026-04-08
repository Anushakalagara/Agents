from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

try:
    from src.models import AgentTraceStep, IncidentAnalysis, IncidentType
    from src.offline_reasoner import build_analysis, clean_sentence, infer_severity
    from src.retrieval import retrieve_references
except ModuleNotFoundError:
    from models import AgentTraceStep, IncidentAnalysis, IncidentType
    from offline_reasoner import build_analysis, clean_sentence, infer_severity
    from retrieval import retrieve_references
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

SYSTEM_PROMPT = """You are an internal incident response agent for support, operations, and data teams.

You must behave like a triage agent:
- classify the incident type
- inspect logs/notes for signals
- retrieve relevant runbooks and policies
- decide whether clarification is needed
- assess severity and escalation
- produce a stakeholder-ready update
- provide a visible agent trace

Stay grounded in the supplied evidence and references only."""


class WorkflowState(TypedDict, total=False):
    query: str
    notes: str
    incident_type: IncidentType
    gathered_evidence: list[str]
    assumptions: list[str]
    missing_information: list[str]
    escalation_recommendation: str
    references: list
    tools_used: list[str]
    agent_trace: list[dict]
    analysis: IncidentAnalysis


def build_llm() -> ChatOpenAI | None:
    openai_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if openai_key:
        return ChatOpenAI(
            model=os.getenv("INCIDENT_AGENT_MODEL", "gpt-4.1-mini"),
            api_key=openai_key,
            temperature=0,
        )

    groq_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if groq_key:
        return ChatOpenAI(
            model=os.getenv("INCIDENT_AGENT_MODEL", "llama-3.3-70b-versatile"),
            api_key=groq_key,
            base_url="https://api.groq.com/openai/v1",
            temperature=0,
        )
    return None


def add_trace(state: WorkflowState, step: str, tool_name: str, decision: str, evidence: list[str]) -> dict:
    trace = list(state.get("agent_trace", []))
    trace.append(
        AgentTraceStep(
            step=step,
            tool_name=tool_name,
            decision=decision,
            evidence=evidence,
        ).model_dump(mode="json")
    )
    tools_used = list(state.get("tools_used", []))
    if tool_name not in tools_used:
        tools_used.append(tool_name)
    return {"agent_trace": trace, "tools_used": tools_used}


def detect_incident_type(query: str, notes: str) -> IncidentType:
    text = f"{query}\n{notes}".lower()
    if any(token in text for token in ["login", "sso", "token", "certificate", "identity", "auth"]):
        return "authentication"
    if any(token in text for token in ["etl", "pipeline", "warehouse", "airflow", "schema mismatch", "stale report"]):
        return "data_pipeline"
    if any(token in text for token in ["504", "timeout", "latency", "slow api", "p95"]):
        return "api_latency"
    if any(token in text for token in ["payment", "billing", "checkout", "transaction"]):
        return "payment"
    return "generic"


def extract_log_signals(query: str, notes: str) -> list[str]:
    combined = f"{query}\n{notes}"
    signals: list[str] = []
    patterns = [
        (r"\b\d{3}\b", "HTTP/status code mentioned"),
        (r"schema mismatch", "Schema mismatch observed"),
        (r"certificate rotation", "Recent certificate rotation referenced"),
        (r"token validation", "Token validation issue observed"),
        (r"airflow", "Airflow or scheduled pipeline platform referenced"),
        (r"deploy(?:ment)?", "Deployment activity referenced"),
        (r"stale", "Stale data or delayed refresh signal"),
    ]
    lowered = combined.lower()
    for pattern, label in patterns:
        if re.search(pattern, lowered):
            signals.append(label)
    if not signals and notes.strip():
        signals.append("Free-form notes provided but no known high-signal pattern matched")
    return signals


def clarification_gaps(query: str, notes: str, references: list, incident_type: IncidentType) -> list[str]:
    text = f"{query}\n{notes}".lower()
    gaps: list[str] = []
    if not any(token in text for token in ["08:", "09:", "10:", "11:", "12:", "started", "since", "time"]):
        gaps.append("Exact incident start time or first observed timestamp")
    if not any(token in text for token in ["all customers", "multiple customers", "region", "customer segment", "internal", "finance"]):
        gaps.append("Blast radius across customers, teams, or regions")
    if not any(token in text for token in ["deploy", "config", "rotation", "release", "schema"]):
        gaps.append("Recent deployment, configuration, or upstream dependency change")
    if not references:
        gaps.append("Supporting runbook or policy evidence")
    if incident_type == "generic":
        gaps.append("More specific failure mode details to classify the incident")
    return gaps


def escalation_recommendation(incident_type: IncidentType, severity_hint: str, missing_information: list[str]) -> str:
    if severity_hint in {"critical", "high"} and incident_type == "authentication":
        return "Escalate to the identity platform owner and incident commander if sign-in failures persist or expand."
    if severity_hint in {"critical", "high"} and incident_type == "data_pipeline":
        return "Escalate to the data platform owner and affected business stakeholders if reporting deadlines are at risk."
    if severity_hint in {"critical", "high"} and incident_type == "api_latency":
        return "Escalate to the service owner and infrastructure/on-call team for latency mitigation and dependency review."
    if missing_information:
        return "Gather the missing context before broad escalation, but prepare the relevant service owner for possible engagement."
    return "Keep the owning team informed and escalate if impact expands or confidence drops further."


def evidence_summary(references: list, signals: list[str]) -> list[str]:
    evidence = list(signals)
    for ref in references[:3]:
        evidence.append(f"{ref.title} referenced from {ref.source}")
    return evidence


def build_workflow():
    llm = build_llm()

    def intake_node(state: WorkflowState) -> WorkflowState:
        incident_type = detect_incident_type(state["query"], state.get("notes", ""))
        update: WorkflowState = {"incident_type": incident_type, "gathered_evidence": [], "assumptions": []}
        update.update(
            add_trace(
                state,
                step="intake",
                tool_name="intake_classifier",
                decision=f"Classified incident as {incident_type}.",
                evidence=[clean_sentence(state["query"])],
            )
        )
        return update

    def log_analysis_node(state: WorkflowState) -> WorkflowState:
        signals = extract_log_signals(state["query"], state.get("notes", ""))
        gathered = list(state.get("gathered_evidence", [])) + signals
        update: WorkflowState = {"gathered_evidence": gathered}
        update.update(
            add_trace(
                state,
                step="log_analysis",
                tool_name="analyze_logs",
                decision="Extracted operational signals from the incident report and notes.",
                evidence=signals or ["No structured signals found in notes."],
            )
        )
        return update

    def retrieve_node(state: WorkflowState) -> WorkflowState:
        refs = retrieve_references(state["query"], state.get("notes", ""), DATA_DIR)
        gathered = list(state.get("gathered_evidence", [])) + evidence_summary(refs, [])
        update: WorkflowState = {"references": refs, "gathered_evidence": gathered}
        update.update(
            add_trace(
                state,
                step="retrieval",
                tool_name="retrieve_runbooks",
                decision=f"Retrieved {len(refs)} references prioritized by runbooks, policies, and support guidance.",
                evidence=[f"{ref.title} ({ref.source})" for ref in refs[:3]],
            )
        )
        return update

    def route_incident(state: WorkflowState) -> Literal["auth_triage", "pipeline_triage", "latency_triage", "payment_triage", "generic_triage"]:
        mapping = {
            "authentication": "auth_triage",
            "data_pipeline": "pipeline_triage",
            "api_latency": "latency_triage",
            "payment": "payment_triage",
            "generic": "generic_triage",
        }
        return mapping[state.get("incident_type", "generic")]

    def specialized_triage(decision: str, assumptions: list[str], evidence: list[str], tool_name: str):
        def node(state: WorkflowState) -> WorkflowState:
            merged_assumptions = list(state.get("assumptions", [])) + assumptions
            update: WorkflowState = {"assumptions": merged_assumptions}
            update.update(add_trace(state, step="specialized_triage", tool_name=tool_name, decision=decision, evidence=evidence))
            return update

        return node

    def severity_node(state: WorkflowState) -> WorkflowState:
        severity_hint, severity_reasoning = infer_severity(f"{state['query']}\n{state.get('notes', '')}")
        escalation = escalation_recommendation(
            state.get("incident_type", "generic"),
            severity_hint,
            state.get("missing_information", []),
        )
        update: WorkflowState = {"escalation_recommendation": escalation}
        update.update(
            add_trace(
                state,
                step="severity_assessment",
                tool_name="classify_severity",
                decision=f"Assessed severity as {severity_hint} and prepared escalation guidance.",
                evidence=[severity_reasoning, escalation],
            )
        )
        return update

    def clarification_node(state: WorkflowState) -> WorkflowState:
        missing = clarification_gaps(
            state["query"],
            state.get("notes", ""),
            state.get("references", []),
            state.get("incident_type", "generic"),
        )
        update: WorkflowState = {"missing_information": missing}
        decision = "Clarification is needed before full confidence." if missing else "Sufficient context available for a confident first response."
        evidence = missing or ["Incident details, notes, and references provide enough context for triage."]
        update.update(add_trace(state, step="clarification", tool_name="clarification_checker", decision=decision, evidence=evidence))
        return update

    def finalize_node(state: WorkflowState) -> WorkflowState:
        if llm is not None:
            try:
                structured_llm = llm.with_structured_output(IncidentAnalysis)
                trace_block = "\n".join(
                    f"- {step['step']} via {step['tool_name']}: {step['decision']}"
                    for step in state.get("agent_trace", [])
                )
                refs_block = "\n\n".join(
                    f"[{idx}] {ref.title} | {ref.source} | {ref.section}\nReason: {ref.rationale}\nExcerpt: {ref.excerpt}"
                    for idx, ref in enumerate(state.get("references", []), start=1)
                ) or "No references found."
                prompt = (
                    f"Incident query:\n{state['query']}\n\n"
                    f"Notes:\n{state.get('notes', '') or 'None provided'}\n\n"
                    f"Incident type: {state.get('incident_type', 'generic')}\n"
                    f"Assumptions: {state.get('assumptions', [])}\n"
                    f"Missing information: {state.get('missing_information', [])}\n"
                    f"Escalation recommendation: {state.get('escalation_recommendation', '')}\n"
                    f"Tools used: {state.get('tools_used', [])}\n"
                    f"Agent trace:\n{trace_block}\n\n"
                    f"References:\n{refs_block}\n\n"
                    "Return a final incident analysis matching the schema exactly. Preserve the agent trace and tools used."
                )
                analysis = structured_llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
                return {"analysis": analysis}
            except Exception:
                pass

        analysis = build_analysis(
            query=state["query"],
            notes=state.get("notes", ""),
            references=state.get("references", []),
            incident_type=state.get("incident_type", "generic"),
            gathered_evidence=state.get("gathered_evidence", []),
            assumptions=state.get("assumptions", []),
            missing_information=state.get("missing_information", []),
            escalation_recommendation=state.get("escalation_recommendation", ""),
            tools_used=state.get("tools_used", []),
            agent_trace=state.get("agent_trace", []),
        )
        return {"analysis": analysis}

    graph = StateGraph(WorkflowState)
    graph.add_node("intake", intake_node)
    graph.add_node("log_analysis", log_analysis_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node(
        "auth_triage",
        specialized_triage(
            "Routed to authentication triage because the incident indicates login, token, or certificate problems.",
            assumptions=["Existing sessions may still work while new authentication attempts fail."],
            evidence=["Signals: SSO, login, token, certificate rotation"],
            tool_name="auth_triage_playbook",
        ),
    )
    graph.add_node(
        "pipeline_triage",
        specialized_triage(
            "Routed to data pipeline triage because the incident references ETL, warehouse, or schema-related failures.",
            assumptions=["Downstream reports may be stale because an upstream refresh or schema dependency failed."],
            evidence=["Signals: ETL, pipeline, warehouse, schema mismatch"],
            tool_name="pipeline_triage_playbook",
        ),
    )
    graph.add_node(
        "latency_triage",
        specialized_triage(
            "Routed to API latency triage because the incident includes timeout or latency indicators.",
            assumptions=["A downstream dependency or service saturation may be driving user-facing degradation."],
            evidence=["Signals: timeout, 504, latency"],
            tool_name="latency_triage_playbook",
        ),
    )
    graph.add_node(
        "payment_triage",
        specialized_triage(
            "Routed to payment triage because the incident references billing, payments, or checkout flows.",
            assumptions=["Third-party validation or processor dependencies may be contributing to the failure."],
            evidence=["Signals: payment, billing, checkout"],
            tool_name="payment_triage_playbook",
        ),
    )
    graph.add_node(
        "generic_triage",
        specialized_triage(
            "Used generic triage because the failure mode is not yet strongly classified.",
            assumptions=["The incident requires more context before a specialized playbook can be applied."],
            evidence=["No dominant incident-type signal detected"],
            tool_name="generic_triage_playbook",
        ),
    )
    graph.add_node("severity", severity_node)
    graph.add_node("clarification", clarification_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "log_analysis")
    graph.add_edge("log_analysis", "retrieve")
    graph.add_conditional_edges("retrieve", route_incident)
    graph.add_edge("auth_triage", "severity")
    graph.add_edge("pipeline_triage", "severity")
    graph.add_edge("latency_triage", "severity")
    graph.add_edge("payment_triage", "severity")
    graph.add_edge("generic_triage", "severity")
    graph.add_edge("severity", "clarification")
    graph.add_edge("clarification", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()


def run_agent(query: str, notes: str = "") -> dict:
    app = build_workflow()
    result = app.invoke({"query": query, "notes": notes})
    analysis = result["analysis"]
    return analysis.model_dump(mode="json")


if __name__ == "__main__":
    demo_result = run_agent(
        "SSO login failures for multiple customers after certificate rotation",
        "Existing sessions still work but new logins fail with token validation error.",
    )
    print(json.dumps(demo_result, indent=2))
