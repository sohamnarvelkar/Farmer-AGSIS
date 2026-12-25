"""AGSIS - Workflow/Agent Orchestration Router"""
import logging
import uuid
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.models import CitizenProfile, EligibilityAssessment
from app.schemas.schemas import WorkflowRequest, WorkflowResponse
from app.core.security import get_current_user_id, get_optional_user_id
from app.core.i18n import msg
from app.graph.workflow import run_agsis_workflow

router = APIRouter(prefix="/workflow", tags=["AI Workflow"])
logger = logging.getLogger("agsis.api.workflow")

DISCLAIMER = (
    "AGSIS provides AI-assisted guidance only. "
    "All eligibility determinations and benefit approvals are made exclusively "
    "by the concerned government authority. This is not official advice."
)

# In-memory session store (use Redis in production)
_workflow_sessions: dict = {}


@router.post("/run", response_model=dict)
async def run_workflow(
    request: WorkflowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Run the full 6-agent AGSIS workflow."""
    # Build profile dict
    profile = {}
    if request.profile:
        profile = request.profile
    else:
        # Load from database
        result = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
        db_profile = result.scalar_one_or_none()
        if db_profile:
            profile = {
                "state": db_profile.state,
                "district": db_profile.district,
                "age": db_profile.age,
                "gender": db_profile.gender,
                "occupation": db_profile.occupation,
                "annual_income": db_profile.annual_income,
                "income_range": db_profile.income_range,
                "education_level": db_profile.education_level,
                "is_bpl": db_profile.is_bpl,
                "is_differently_abled": db_profile.is_differently_abled,
                "family_size": db_profile.family_size,
                "caste_category": db_profile.caste_category,
                "primary_goal": db_profile.primary_goal,
                "consent_given": db_profile.consent_given,
            }

    if not profile:
        raise HTTPException(
            status_code=400,
            detail="No profile found. Please create a citizen profile first or provide profile data."
        )

    logger.info(f"[WorkflowAPI] Starting workflow for user {user_id}. Demo: {request.demo_mode}")

    # Run the workflow
    final_state = await run_agsis_workflow(
        citizen_profile=profile,
        user_id=user_id,
        language=request.language,
        is_demo=request.demo_mode,
    )

    # Store session for retrieval
    session_id = final_state.get("session_id")
    _workflow_sessions[session_id] = final_state

    # Build response
    return {
        "session_id": session_id,
        "agent_statuses": final_state.get("agent_statuses", []),
        "trace_id": final_state.get("trace_id"),
        "candidate_schemes": final_state.get("candidate_schemes", []),
        "eligibility_results": final_state.get("eligibility_results", []),
        "document_requirements": final_state.get("document_requirements", []),
        "application_roadmaps": final_state.get("application_roadmaps", []),
        "verification_result": final_state.get("verification_result"),
        "final_response": final_state.get("final_response", ""),
        "follow_up_questions": final_state.get("follow_up_questions", []),
        "missing_fields": final_state.get("missing_fields", []),
        "warnings": final_state.get("warnings", []),
        "errors": final_state.get("errors", []),
        "disclaimer": msg(request.language, "disclaimer_workflow"),
    }


@router.get("/session/{session_id}", response_model=dict)
async def get_session(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Retrieve a previous workflow session."""
    session = _workflow_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return session


@router.post("/demo", response_model=dict)
async def run_demo_workflow(
    language: str = "en",
    user_id: str = Depends(get_current_user_id),
):
    """
    Run the demo workflow with sample farmer profile.
    Clearly marked as DEMO data.
    """
    demo_profile = {
        "state": "maharashtra",
        "district": "bhandara",
        "age": 38,
        "gender": "male",
        "occupation": "small_farmer",
        "farmer_category": "small",
        "land_holding_acres": 3.5,
        "land_ownership_type": "owned",
        "primary_crops": ["rice", "wheat", "pulses"],
        "irrigation_source": "rainfed",
        "annual_income": 120000,
        "income_range": "1l_1.5l",
        "is_bpl": False,
        "caste_category": "OBC",
        "has_kcc": False,
        "has_pm_kisan_registration": True,
        "bank_account_aadhaar_seeded": True,
        "primary_goal": "Find crop insurance (PMFBY), solar pump (PM-KUSUM), micro-irrigation & income support for my 3.5-acre farm in Maharashtra",
        "consent_given": True,
        "is_demo_data": True,
    }

    logger.info(f"[WorkflowAPI] Running FARMER DEMO workflow for user {user_id}")

    final_state = await run_agsis_workflow(
        citizen_profile=demo_profile,
        user_id=user_id,
        language=language,
        is_demo=True,
    )

    session_id = final_state.get("session_id")
    _workflow_sessions[session_id] = final_state

    return {
        "session_id": session_id,
        "demo_mode": True,
        "demo_profile": demo_profile,
        "demo_disclaimer": (
            "⚠ DEMO DATA: The farmer profile used in this demonstration is a sample profile. "
            "Name: Ramesh Patil. Location: Bhandara, Maharashtra (3.5 acres, Small Farmer). "
            "This demonstration is for evaluation purposes only."
        ),
        "agent_statuses": final_state.get("agent_statuses", []),
        "trace_id": final_state.get("trace_id"),
        "candidate_schemes": final_state.get("candidate_schemes", []),
        "eligibility_results": final_state.get("eligibility_results", []),
        "document_requirements": final_state.get("document_requirements", []),
        "application_roadmaps": final_state.get("application_roadmaps", []),
        "verification_result": final_state.get("verification_result"),
        "final_response": final_state.get("final_response", ""),
        "warnings": final_state.get("warnings", []),
        "errors": final_state.get("errors", []),
        "disclaimer": msg(language, "disclaimer_workflow"),
    }
