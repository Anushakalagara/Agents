import argparse
import json
from pathlib import Path

from src.agent import run_agent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Incident Response Agent for internal ops teams")
    parser.add_argument("query", nargs="?", help="Incident query or incident title")
    parser.add_argument("--notes", default="", help="Optional inline notes or logs")
    parser.add_argument("--notes-file", help="Optional path to a notes or log file")
    parser.add_argument("--format", choices=["pretty", "json"], default="pretty")
    return parser.parse_args()


def load_notes(args: argparse.Namespace) -> str:
    parts = []
    if args.notes:
        parts.append(args.notes.strip())
    if args.notes_file:
        parts.append(Path(args.notes_file).read_text(encoding="utf-8").strip())
    return "\n\n".join(part for part in parts if part)


def render_pretty(result: dict) -> str:
    actions = "\n".join(f"- {item}" for item in result["recommended_actions"])
    questions = "\n".join(f"- {item}" for item in result["investigation_questions"])
    missing_info = "\n".join(f"- {item}" for item in result["missing_information"]) or "- None"
    evidence = "\n".join(f"- {item}" for item in result["gathered_evidence"]) or "- None"
    assumptions = "\n".join(f"- {item}" for item in result["assumptions"]) or "- None"
    trace = "\n".join(
        f"- {step['step']} via {step['tool_name']}: {step['decision']}"
        for step in result["agent_trace"]
    ) or "- No trace available"
    refs = "\n".join(
        f"- {ref['title']} [{ref['source']} | {ref['section']}]\n  {ref['rationale']}"
        for ref in result["references"]
    ) or "- No references found"

    return (
        f"INCIDENT RESPONSE REPORT\n"
        f"Severity: {result['severity_hint'].upper()} | Confidence: {result['confidence'].upper()}\n\n"
        f"INCIDENT TYPE\n{result['incident_type']}\n\n"
        f"INCIDENT SUMMARY\n{result['incident_summary']}\n\n"
        f"LIKELY CAUSE\n{result['likely_cause']}\n\n"
        f"SEVERITY ASSESSMENT\n{result['severity_hint'].upper()} - {result['severity_reasoning']}\n\n"
        f"ESCALATION RECOMMENDATION\n{result['escalation_recommendation']}\n\n"
        f"CUSTOMER IMPACT\n{result['customer_impact']}\n\n"
        f"CLARIFICATION NEEDED\n{result['clarification_needed']}\n\n"
        f"MISSING INFORMATION\n{missing_info}\n\n"
        f"GATHERED EVIDENCE\n{evidence}\n\n"
        f"ASSUMPTIONS\n{assumptions}\n\n"
        f"RECOMMENDED ACTIONS\n{actions}\n\n"
        f"INVESTIGATION QUESTIONS\n{questions}\n\n"
        f"TOOLS USED\n{', '.join(result['tools_used'])}\n\n"
        f"AGENT TRACE\n{trace}\n\n"
        f"EMAIL UPDATE DRAFT\n{result['email_update_draft']}\n\n"
        f"REFERENCES\n{refs}"
    )
def main() -> None:
    args = parse_args()
    if not args.query:
        print("Usage examples:")
        print('  python main.py "Finance dashboard data is stale and today\'s revenue report is missing"')
        print('  python main.py "SSO login failures for multiple customers" --notes "Existing sessions still work but new logins fail"')
        print('  python main.py "ETL pipeline failed" --notes-file data\\incidents\\sample_incident_notes.log --format json')
        return
    result = run_agent(args.query, notes=load_notes(args))
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_pretty(result))


if __name__ == "__main__":
    main()
