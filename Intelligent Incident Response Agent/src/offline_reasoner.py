from __future__ import annotations

import re

try:
    from src.models import IncidentAnalysis, RetrievedReference
except ModuleNotFoundError:
    from models import IncidentAnalysis, RetrievedReference


def clean_sentence(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text).strip()
    normalized = re.sub(r"([.!?]){2,}", r"\1", normalized)
    normalized = re.sub(r"\s+([,.!?;:])", r"\1", normalized)
    return normalized


def format_action_lines(actions: list[str], limit: int = 3) -> str:
    selected = actions[:limit]
    return "\n".join(f"{idx}. {clean_sentence(action).rstrip('.')}" for idx, action in enumerate(selected, start=1))


def infer_severity(text: str) -> tuple[str, str]:
    critical = ["sev1", "outage", "all customers", "data loss", "payments blocked"]
    high = [
        "sev2",
        "multiple customers",
        "certificate rotation",
        "login failure",
        "revenue report",
        "finance dashboard",
        "etl failed",
    ]
    medium = ["stale", "delay", "partial", "intermittent", "slow"]

    lowered = text.lower()
    if any(token in lowered for token in critical):
        return "critical", "The report suggests broad outage risk or severe business impact."
    if any(token in lowered for token in high):
        return "high", "The issue appears to affect a critical workflow or key business process."
    if any(token in lowered for token in medium):
        return "medium", "The issue appears material but not clearly business-critical from current evidence."
    return "low", "Only limited impact signals are present so far."


def likely_cause(text: str) -> str:
    lowered = text.lower()
    rules = [
        (
            ["login", "sso", "token", "certificate"],
            "Authentication certificate or token validation handling is the leading hypothesis.",
        ),
        (
            ["etl", "pipeline", "warehouse", "schema mismatch", "airflow"],
            "An upstream schema or pipeline failure likely interrupted expected data refreshes.",
        ),
        (
            ["timeout", "latency", "504"],
            "A downstream service slowdown or dependency saturation likely caused the incident.",
        ),
        (
            ["payment", "billing", "checkout"],
            "A payment integration or validation dependency is the most likely source.",
        ),
    ]
    for triggers, message in rules:
        if any(token in lowered for token in triggers):
            return message
    return "The available evidence suggests a regression or dependency failure, but more logs are needed for root cause confidence."


def recommended_actions(text: str, references: list[RetrievedReference]) -> list[str]:
    lowered = text.lower()
    actions = [
        "Confirm the blast radius across customers, teams, regions, or internal workflows.",
        "Check the most recent deployment, configuration change, or upstream dependency event near incident start time.",
        "Validate the top retrieved runbook before broader recovery steps such as restarts or rollback.",
    ]
    if any(token in lowered for token in ["etl", "pipeline", "warehouse", "airflow"]):
        actions.append("Inspect the failing pipeline step, identify the first exact error, and retry from the last safe checkpoint.")
    if any(token in lowered for token in ["login", "sso", "token", "certificate"]):
        actions.append("Check identity provider status, token expiry settings, and any recent certificate or auth configuration changes.")
    if any(token in lowered for token in ["timeout", "latency", "504"]):
        actions.append("Review latency dashboards and dependency health for saturation, pool exhaustion, or timeout spikes.")
    if references:
        actions.append(f"Use {references[0].title} ({references[0].source}) as the primary documented reference.")
    return actions[:5]


def customer_impact(text: str) -> str:
    lowered = text.lower()
    if "all customers" in lowered or "outage" in lowered:
        return "Likely broad customer-facing impact."
    if "multiple customers" in lowered or "login" in lowered or "sso" in lowered:
        return "Customer-facing authentication appears impacted for at least a subset of users."
    if "finance dashboard" in lowered or "revenue report" in lowered:
        return "Internal reporting and finance operations are impacted because business data appears stale or missing."
    if "etl" in lowered or "pipeline" in lowered:
        return "Primary impact appears to be on internal data and operations workflows."
    return "Impact scope is still being assessed."


def investigation_questions(text: str) -> list[str]:
    prompts = [
        "When exactly did the issue begin, and what changed in the hour before that?",
        "Is the incident isolated to one region, service, customer segment, or integration?",
        "Which metric, alert, or log line should be used to confirm recovery?",
    ]
    if "deploy" not in text.lower():
        prompts.append("Was there a recent deployment, config change, certificate rotation, or schema update?")
    return prompts[:4]


def email_update_draft(
    query: str,
    summary: str,
    impact: str,
    cause: str,
    confidence: str,
    actions: list[str],
    references: list[RetrievedReference],
    severity: str,
) -> str:
    action_lines = format_action_lines(actions, limit=3)
    ref_line = (
        f"Primary references: {', '.join(ref.title for ref in references[:2])}."
        if references
        else "Primary references: internal heuristics only."
    )
    return (
        f"Subject: Incident update - {severity.upper()} - {query.strip()}\n\n"
        "Team,\n\n"
        f"We are actively investigating an incident related to: {summary}\n\n"
        f"Current impact: {impact}\n"
        f"Working theory: {cause}\n"
        f"Confidence: {confidence.title()}\n\n"
        "Immediate actions underway:\n"
        f"{action_lines}\n\n"
        f"{ref_line}\n"
        "Next update will follow after the next verification checkpoint.\n"
    )


def build_analysis(
    query: str,
    notes: str,
    references: list[RetrievedReference],
    incident_type: str,
    gathered_evidence: list[str],
    assumptions: list[str],
    missing_information: list[str],
    escalation_recommendation: str,
    tools_used: list[str],
    agent_trace: list[dict],
) -> IncidentAnalysis:
    combined = f"{query}\n{notes}".strip()
    severity, severity_reasoning = infer_severity(combined)
    summary_notes = clean_sentence(notes)
    summary = clean_sentence(f"Incident reported: {query.strip()}.")
    if summary_notes:
        summary = clean_sentence(f"{summary} Supporting notes: {summary_notes[:220]}.")
    cause = clean_sentence(likely_cause(combined))
    actions = recommended_actions(combined, references)
    impact = customer_impact(combined)
    confidence = "medium" if references and not missing_information else "low"
    clarification_needed = bool(missing_information)

    return IncidentAnalysis(
        incident_type=incident_type,  # type: ignore[arg-type]
        incident_summary=summary,
        likely_cause=cause,
        recommended_actions=actions,
        severity_hint=severity,
        severity_reasoning=severity_reasoning,
        customer_impact=impact,
        confidence=confidence,
        clarification_needed=clarification_needed,
        missing_information=missing_information,
        escalation_recommendation=escalation_recommendation,
        gathered_evidence=gathered_evidence,
        assumptions=assumptions,
        investigation_questions=investigation_questions(combined),
        email_update_draft=email_update_draft(
            query=query,
            summary=summary,
            impact=impact,
            cause=cause,
            confidence=confidence,
            actions=actions,
            references=references,
            severity=severity,
        ),
        references=references,
        tools_used=tools_used,
        agent_trace=agent_trace,
    )


if __name__ == "__main__":
    demo = build_analysis(
        query="SSO login failures for multiple customers after certificate rotation",
        notes="Existing sessions still work but new logins fail with token validation error.",
        references=[],
        incident_type="authentication",
        gathered_evidence=["Token validation errors observed in new sessions."],
        assumptions=["Identity-provider reachability is still under investigation."],
        missing_information=["Exact incident start time", "Blast radius by customer"],
        escalation_recommendation="Escalate to the identity platform owner if customer-facing sign-in failures continue.",
        tools_used=["intake_classifier", "clarification_checker"],
        agent_trace=[
            {
                "step": "intake",
                "tool_name": "intake_classifier",
                "decision": "Classified the incident as authentication related.",
                "evidence": ["Keywords: SSO, login, token, certificate rotation"],
            }
        ],
    )
    print(demo.model_dump_json(indent=2))
