"""
AGSIS - LangGraph Multi-Agent Workflow Orchestrator
Implements the complete 6-agent pipeline with conditional routing.
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Literal

from langgraph.graph import StateGraph, END
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from app.graph.state import AGSISWorkflowState
from app.agents.citizen_profiling import run_citizen_profiling_agent
from app.agents.scheme_discovery import run_scheme_discovery_agent
from app.agents.eligibility_assessment import run_eligibility_assessment_agent
from app.agents.document_intelligence import run_document_intelligence_agent
from app.agents.application_guidance import run_application_guidance_agent
from app.agents.verification import run_verification_agent

logger = logging.getLogger("agsis.graph.workflow")

MAX_FOLLOW_UPS = 2


# ─── Routing Functions ────────────────────────────────────────────────────────

def route_after_profiling(state: AGSISWorkflowState) -> Literal["ask_follow_up", "scheme_discovery"]:
    """Route to follow-up if critical info is missing, else proceed to discovery."""
    missing = state.get("missing_fields", [])
    required_missing = [f for f in missing if "(recommended)" not in f]
    follow_up_count = state.get("follow_up_count", 0)

    if required_missing and follow_up_count < MAX_FOLLOW_UPS:
        logger.info(f"[Routing] Missing required fields: {required_missing}. Routing to follow-up.")
        return "ask_follow_up"

    logger.info("[Routing] Profile sufficient. Routing to scheme discovery.")
    return "scheme_discovery"


def route_after_verification(state: AGSISWorkflowState) -> Literal["end", "flag_for_review"]:
    """Route to end or manual review based on verification result."""
    vr = state.get("verification_result", {})
    if vr and not vr.get("final_response_approved", True):
        logger.warning("[Routing] Verification failed. Flagging for review.")
        return "flag_for_review"
    return "end"


# ─── Node Functions ───────────────────────────────────────────────────────────

def ask_follow_up_node(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """Increment follow-up count. In API context, the response will include follow-up questions."""
    logger.info("[FollowUpNode] Incrementing follow-up counter.")
    return {
        **state,
        "follow_up_count": state.get("follow_up_count", 0) + 1,
        "current_agent": "FollowUpCollector",
    }


def flag_for_review_node(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """Flag response for manual review when verification fails."""
    logger.warning("[FlagForReviewNode] Response flagged for manual review.")
    warnings = list(state.get("warnings", []))
    warnings.append(
        "⚠ Some information could not be verified against official sources. "
        "This response requires manual review before acting on it. "
        "Please verify eligibility and scheme details directly with the government authority."
    )
    return {
        **state,
        "warnings": warnings,
        "workflow_complete": True,
        "needs_revision": True,
    }


# ─── Build the Graph ──────────────────────────────────────────────────────────

def build_workflow() -> StateGraph:
    """Construct and compile the AGSIS LangGraph workflow."""
    workflow = StateGraph(AGSISWorkflowState)

    # Add nodes
    workflow.add_node("citizen_profiling", run_citizen_profiling_agent)
    workflow.add_node("ask_follow_up", ask_follow_up_node)
    workflow.add_node("scheme_discovery", run_scheme_discovery_agent)
    workflow.add_node("eligibility_assessment", run_eligibility_assessment_agent)
    workflow.add_node("document_intelligence", run_document_intelligence_agent)
    workflow.add_node("application_guidance", run_application_guidance_agent)
    workflow.add_node("verification", run_verification_agent)
    workflow.add_node("flag_for_review", flag_for_review_node)

    # Entry point
    workflow.set_entry_point("citizen_profiling")

    # Edges
    workflow.add_conditional_edges(
        "citizen_profiling",
        route_after_profiling,
        {
            "ask_follow_up": "ask_follow_up",
            "scheme_discovery": "scheme_discovery",
        },
    )

    # After follow-up, re-run profiling
    workflow.add_edge("ask_follow_up", "citizen_profiling")

    # Linear pipeline
    workflow.add_edge("scheme_discovery", "eligibility_assessment")
    workflow.add_edge("eligibility_assessment", "document_intelligence")
    workflow.add_edge("document_intelligence", "application_guidance")
    workflow.add_edge("application_guidance", "verification")

    # Verification routing
    workflow.add_conditional_edges(
        "verification",
        route_after_verification,
        {
            "end": END,
            "flag_for_review": "flag_for_review",
        },
    )
    workflow.add_edge("flag_for_review", END)

    return workflow.compile()


# Compile the workflow once at module level
agsis_workflow = build_workflow()


@traceable(name="AGSIS_MultiAgent_Workflow", run_type="chain")
async def run_agsis_workflow(
    citizen_profile: dict,
    user_id: str = None,
    language: str = "en",
    is_demo: bool = False,
    follow_up_answers: dict = None,
) -> AGSISWorkflowState:
    """
    Run the complete AGSIS multi-agent workflow.
    Returns the final state.
    """
    session_id = str(uuid.uuid4())
    logger.info(f"[Workflow] Starting AGSIS workflow. Session: {session_id}")

    initial_state: AGSISWorkflowState = {
        "session_id": session_id,
        "user_id": user_id,
        "language": language,
        "is_demo": is_demo,
        "citizen_profile": citizen_profile,
        "consent_given": citizen_profile.get("consent_given", False),
        "missing_fields": [],
        "validation_errors": [],
        "profile_confidence_notes": [],
        "profile_complete": False,
        "follow_up_questions": [],
        "follow_up_answers": follow_up_answers or {},
        "follow_up_count": 0,
        "candidate_schemes": [],
        "discovery_query": "",
        "total_schemes_searched": 0,
        "eligibility_results": [],
        "document_requirements": [],
        "uploaded_document_observations": [],
        "application_roadmaps": [],
        "verification_result": None,
        "verification_retries": 0,
        "agent_statuses": [],
        "current_agent": "Starting",
        "final_response": "",
        "warnings": [],
        "errors": [],
        "workflow_complete": False,
        "needs_revision": False,
    }

    try:
        # Run the compiled graph with LangSmith metadata
        run_config = {
            "run_name": "AGSIS_LangGraph_Pipeline",
            "tags": ["agsis", "langgraph", "demo" if is_demo else "production"],
            "metadata": {
                "session_id": session_id,
                "language": language,
                "is_demo": is_demo,
            },
        }
        final_state = await agsis_workflow.ainvoke(initial_state, config=run_config)
        run_tree = get_current_run_tree()
        if run_tree:
            final_state["trace_id"] = str(run_tree.id)
        logger.info(
            f"[Workflow] Completed. Session: {session_id}. "
            f"Schemes: {len(final_state.get('candidate_schemes', []))}. "
            f"Trace: {final_state.get('trace_id')}"
        )
        return final_state

    except Exception as e:
        logger.error(f"[Workflow] Fatal error in session {session_id}: {e}", exc_info=True)
        initial_state["errors"] = [f"Workflow error: {str(e)}"]
        initial_state["workflow_complete"] = True
        initial_state["final_response"] = (
            "An error occurred during the workflow. Please try again or contact support."
        )
        return initial_state
