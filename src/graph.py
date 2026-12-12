"""
LangGraph Multi-Agent System for Enterprise BI & Data Analytics.

Architecture:
    START -> supervisor_planner
          -> [parallel Send() fan-out to selected specialists]
             (troubleshooter | performance_tuner | enterprise_reporter | bi_administrator | rest_api_integrator)
          -> synthesizer
          -> quality_reviewer (Maker-Checker Reflection)
          -> (if gaps found & revision_count < 1 -> synthesizer, else -> END)
"""

from __future__ import annotations

import operator
import time
from typing import Annotated, Literal
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from src.config import get_model
from src.tools import (
    analyze_query_bottleneck,
    audit_rbac_and_service_principal,
    audit_semantic_lineage,
    check_report_sla_impact,
    diagnose_rest_api_issue,
    estimate_capacity_headroom,
    generate_rest_api_pattern,
    inspect_refresh_pipeline,
    lookup_bi_error_code,
    recommend_capacity_sku_action,
)

SpecialistKey = Literal[
    "troubleshooter",
    "performance_tuner",
    "enterprise_reporter",
    "bi_administrator",
    "rest_api_integrator",
]

SPECIALIST_LABELS: dict[str, str] = {
    "troubleshooter": "Troubleshooting Specialist",
    "performance_tuner": "Performance Tuning Specialist",
    "enterprise_reporter": "Enterprise Reporting Specialist",
    "bi_administrator": "BI Administration Specialist",
    "rest_api_integrator": "REST API Integration Specialist",
}


# ---------------------------------------------------------------------------
# Structured Output Schemas (Groq strict json_schema compatible)
# ---------------------------------------------------------------------------
class SpecialistTask(BaseModel):
    specialist: SpecialistKey = Field(description="Which BI specialist agent to invoke.")
    sub_task: str = Field(description="Focused, concrete task for this specialist.")
    rationale: str = Field(description="Why this specialist is needed for the request.")


class DispatchPlan(BaseModel):
    incident_title: str = Field(description="Short 4-8 word title summarizing the BI request.")
    severity: Literal["Low", "Medium", "High", "Critical"] = Field(
        description="Operational severity assessment."
    )
    triage_summary: str = Field(
        description="2-sentence supervisor triage summary explaining the decomposition strategy."
    )
    tasks: list[SpecialistTask] = Field(
        min_length=1,
        max_length=5,
        description="List of distinct specialists to run in parallel.",
    )


class QualityReview(BaseModel):
    approved: bool = Field(
        description="True if the synthesized brief is complete, accurate, and covers all dispatched sub-domains."
    )
    score: int = Field(
        ge=1,
        le=10,
        description="Overall quality score from 1 to 10.",
    )
    critique: str = Field(
        description="Concise review feedback: strengths and any specific gaps to fix."
    )


# ---------------------------------------------------------------------------
# Graph State
# ---------------------------------------------------------------------------
class SpecialistResult(TypedDict):
    specialist: str
    label: str
    sub_task: str
    output: str
    elapsed_sec: float


class BIState(TypedDict):
    request: str
    platform_context: str
    incident_title: str
    severity: str
    triage_summary: str
    tasks: list[dict]
    specialist_results: Annotated[list[SpecialistResult], operator.add]
    draft_brief: str
    review_approved: bool
    review_score: int
    review_critique: str
    revision_count: int


class SpecialistWorkerState(TypedDict):
    request: str
    platform_context: str
    specialist: str
    sub_task: str


# ---------------------------------------------------------------------------
# Specialist Agent Builders
# ---------------------------------------------------------------------------
def _build_specialist_agents():
    model = get_model(temperature=0.0, max_tokens=700)

    return {
        "troubleshooter": create_agent(
            model=model,
            tools=[lookup_bi_error_code, inspect_refresh_pipeline],
            system_prompt=(
                "You are a Senior BI Troubleshooting Engineer. Use your diagnostic tools to isolate "
                "root causes of refresh failures, gateway timeouts, and HTTP/DB errors. "
                "Respond concisely with: 1) Likely Root Cause, 2) Diagnostic Steps, 3) Immediate Fix."
            ),
        ),
        "performance_tuner": create_agent(
            model=model,
            tools=[analyze_query_bottleneck, estimate_capacity_headroom],
            system_prompt=(
                "You are a BI Performance Tuning Architect (SQL, DAX, Semantic Models, Capacity). "
                "Use your tools to identify query/refresh bottlenecks and concurrency risks. "
                "Respond concisely with concrete tuning actions and an optimized SQL/DAX pattern if relevant."
            ),
        ),
        "enterprise_reporter": create_agent(
            model=model,
            tools=[check_report_sla_impact, audit_semantic_lineage],
            system_prompt=(
                "You are an Enterprise Reporting Lead. Use your tools to assess SLA impact, "
                "subscription scheduling, semantic lineage, and RLS governance. "
                "Respond concisely with reporting reliability and stakeholder communication steps."
            ),
        ),
        "bi_administrator": create_agent(
            model=model,
            tools=[audit_rbac_and_service_principal, recommend_capacity_sku_action],
            system_prompt=(
                "You are a Principal BI Platform Administrator. Use your tools to audit RBAC, "
                "service principal permissions, tenant settings, and capacity governance. "
                "Respond concisely with least-privilege admin actions."
            ),
        ),
        "rest_api_integrator": create_agent(
            model=model,
            tools=[diagnose_rest_api_issue, generate_rest_api_pattern],
            system_prompt=(
                "You are a BI REST API & Automation Engineer. Use your tools to diagnose OAuth2/429/202 "
                "issues and provide a clean, production-ready Python or cURL integration snippet."
            ),
        ),
    }


# ---------------------------------------------------------------------------
# Graph Nodes
# ---------------------------------------------------------------------------
def supervisor_planner(state: BIState) -> dict:
    """Analyze the BI problem and dispatch only the relevant specialists in parallel."""
    model = get_model(temperature=0.0, max_tokens=700)
    planner = model.with_structured_output(DispatchPlan, method="json_schema", strict=True)

    prompt = (
        "You are the Principal BI Incident & Architecture Supervisor.\n"
        "Available specialists:\n"
        "- troubleshooter: error codes, gateway failures, refresh pipeline breakdowns\n"
        "- performance_tuner: slow SQL/DAX queries, timeouts, indexing, incremental refresh, capacity contention\n"
        "- enterprise_reporter: scheduled exports/PDFs, SLAs, semantic lineage, RLS\n"
        "- bi_administrator: RBAC, service principals, tenant settings, workspace/capacity governance\n"
        "- rest_api_integrator: REST APIs, OAuth2 tokens, 429 rate limits, async polling, Python/cURL automation\n\n"
        "Select ONLY the specialists truly needed (1 to 5, no duplicates) and write a sharp sub_task for each.\n\n"
        f"Platform Context: {state['platform_context']}\n"
        f"User Request:\n{state['request']}"
    )
    plan: DispatchPlan = planner.invoke(prompt)

    # Deduplicate specialist keys while preserving order
    seen: set[str] = set()
    unique_tasks: list[dict] = []
    for t in plan.tasks:
        if t.specialist not in seen:
            seen.add(t.specialist)
            unique_tasks.append(t.model_dump())

    return {
        "incident_title": plan.incident_title,
        "severity": plan.severity,
        "triage_summary": plan.triage_summary,
        "tasks": unique_tasks,
    }


def dispatch_specialists(state: BIState) -> list[Send]:
    """Fan out to the chosen specialists in parallel via LangGraph Send."""
    return [
        Send(
            "run_specialist",
            {
                "request": state["request"],
                "platform_context": state["platform_context"],
                "specialist": task["specialist"],
                "sub_task": task["sub_task"],
            },
        )
        for task in state["tasks"]
    ]


def run_specialist(state: SpecialistWorkerState) -> dict:
    """Execute a single specialist agent with its dedicated tools."""
    agents = _build_specialist_agents()
    key = state["specialist"]
    agent = agents[key]

    start = time.perf_counter()
    prompt = (
        f"Platform Context: {state['platform_context']}\n"
        f"Original Incident/Request: {state['request']}\n\n"
        f"Your Assigned Sub-Task: {state['sub_task']}"
    )
    result = agent.invoke({"messages": [HumanMessage(content=prompt)]})
    elapsed = round(time.perf_counter() - start, 2)
    content = result["messages"][-1].content.strip()

    return {
        "specialist_results": [
            {
                "specialist": key,
                "label": SPECIALIST_LABELS.get(key, key),
                "sub_task": state["sub_task"],
                "output": content,
                "elapsed_sec": elapsed,
            }
        ]
    }


def synthesizer(state: BIState) -> dict:
    """Merge parallel specialist findings into an executive BI remediation brief."""
    model = get_model(temperature=0.1, max_tokens=1600)

    findings_block = "\n\n".join(
        f"### {item['label']} ({item['elapsed_sec']}s)\n"
        f"**Assigned Task:** {item['sub_task']}\n"
        f"{item['output']}"
        for item in state["specialist_results"]
    )

    revision_note = ""
    if state.get("revision_count", 0) > 0 or state.get("review_critique"):
        revision_note = (
            f"\n\nPrevious Draft Critique to Address:\n{state['review_critique']}\n"
            f"Previous Draft:\n{state.get('draft_brief', '')}"
        )

    prompt = (
        "You are the Executive BI Lead synthesizing parallel specialist reports into one "
        "clear, actionable **Enterprise BI Remediation & Architecture Brief**.\n\n"
        "Structure the response in clean Markdown with these sections:\n"
        "1. **Executive Summary & Root Cause**\n"
        "2. **Immediate Mitigations (Next 30 Minutes)**\n"
        "3. **Sub-Domain Action Plan** (grouped cleanly by the specialists involved)\n"
        "4. **Production-Ready Code / SQL / REST Snippet** (if applicable)\n"
        "5. **Long-Term Prevention & Governance**\n\n"
        f"Incident: {state['incident_title']} (Severity: {state['severity']})\n"
        f"Platform Context: {state['platform_context']}\n"
        f"User Request: {state['request']}\n\n"
        f"Specialist Findings:\n{findings_block}"
        f"{revision_note}"
    )

    response = model.invoke(prompt)
    return {"draft_brief": response.content.strip()}


def quality_reviewer(state: BIState) -> dict:
    """Maker-Checker reflection node verifying completeness and technical quality."""
    model = get_model(temperature=0.0, max_tokens=500)
    reviewer = model.with_structured_output(QualityReview, method="json_schema", strict=True)

    dispatched = ", ".join(t["specialist"] for t in state["tasks"])
    prompt = (
        "You are a Principal BI Quality Reviewer (Maker-Checker).\n"
        "Evaluate the synthesized brief against the original request and dispatched specialists.\n"
        "Check:\n"
        "- Are all dispatched sub-domains covered with concrete, non-generic steps?\n"
        "- Are there clear immediate vs. long-term actions?\n"
        "- If REST API or SQL/DAX tuning was requested, is a practical code snippet included?\n\n"
        f"Original Request: {state['request']}\n"
        f"Dispatched Specialists: {dispatched}\n\n"
        f"Synthesized Brief:\n{state['draft_brief']}"
    )
    review: QualityReview = reviewer.invoke(prompt)

    return {
        "review_approved": review.approved,
        "review_score": review.score,
        "review_critique": review.critique,
        "revision_count": state.get("revision_count", 0) + 1,
    }


def route_after_review(state: BIState) -> str:
    """Allow at most 1 automatic revision loop if the Maker-Checker flags gaps."""
    if not state["review_approved"] and state["revision_count"] <= 1:
        return "synthesizer"
    return END


def build_bi_graph():
    """Compile and return the LangGraph multi-agent workflow."""
    builder = StateGraph(BIState)
    builder.add_node("supervisor_planner", supervisor_planner)
    builder.add_node("run_specialist", run_specialist)
    builder.add_node("synthesizer", synthesizer)
    builder.add_node("quality_reviewer", quality_reviewer)

    builder.add_edge(START, "supervisor_planner")
    builder.add_conditional_edges("supervisor_planner", dispatch_specialists, ["run_specialist"])
    builder.add_edge("run_specialist", "synthesizer")
    builder.add_edge("synthesizer", "quality_reviewer")
    builder.add_conditional_edges("quality_reviewer", route_after_review, ["synthesizer", END])

    return builder.compile()
