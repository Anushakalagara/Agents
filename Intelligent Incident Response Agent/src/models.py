from typing import Literal

from pydantic import BaseModel, Field


SeverityLevel = Literal["critical", "high", "medium", "low"]
IncidentType = Literal["authentication", "data_pipeline", "api_latency", "payment", "generic"]


class RetrievedReference(BaseModel):
    title: str = Field(description="Human readable document title")
    source: str = Field(description="Relative source path")
    section: str = Field(description="Chunk or section label")
    rationale: str = Field(description="Why the document was retrieved")
    excerpt: str = Field(description="Supporting excerpt")


class AgentTraceStep(BaseModel):
    step: str = Field(description="Workflow stage name")
    tool_name: str = Field(description="Tool or node used at this stage")
    decision: str = Field(description="Decision or conclusion produced at this stage")
    evidence: list[str] = Field(default_factory=list, description="Key evidence used at this step")


class IncidentAnalysis(BaseModel):
    incident_type: IncidentType
    incident_summary: str
    likely_cause: str
    recommended_actions: list[str]
    severity_hint: SeverityLevel
    severity_reasoning: str
    customer_impact: str
    confidence: str
    clarification_needed: bool
    missing_information: list[str]
    escalation_recommendation: str
    gathered_evidence: list[str]
    assumptions: list[str]
    investigation_questions: list[str]
    email_update_draft: str
    references: list[RetrievedReference]
    tools_used: list[str]
    agent_trace: list[AgentTraceStep]
