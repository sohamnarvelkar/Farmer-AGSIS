"""
AGSIS - Agent 5: Application Guidance Agent
Generates personalized, step-by-step application roadmaps from verified scheme data.
"""
import logging
from typing import List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from langsmith import traceable

from app.graph.state import AGSISWorkflowState, ApplicationRoadmapState, ApplicationStep
from app.services.scheme_seed import SEED_SCHEMES
from app.core.llm import invoke_structured_llm
from app.core.i18n import msg

logger = logging.getLogger("agsis.agents.guidance")


class RoadmapTip(BaseModel):
    scheme_id: str
    authority_note: str


class GuidanceLLMOutput(BaseModel):
    """Structured LLM output for Application Guidance Agent."""
    scheme_notes: List[RoadmapTip] = Field(default_factory=list)

APPLICATION_DISCLAIMER = (
    "AGSIS does NOT submit applications or make payments. "
    "This roadmap is for preparation guidance only. "
    "Official portals listed are as published and may change. "
    "Deadlines are only shown when officially verified."
)


def build_roadmap(scheme: dict, profile: dict) -> ApplicationRoadmapState:
    """Build a step-by-step application roadmap for a scheme."""
    scheme_name = scheme.get("scheme_name", "")
    official_portal = scheme.get("official_portal_url")
    deadline = None  # Only display if scheme explicitly has a verified deadline
    if scheme.get("deadline_verified") and scheme.get("application_deadline"):
        deadline = scheme["application_deadline"]

    warnings = [APPLICATION_DISCLAIMER]
    if not official_portal:
        warnings.append(
            "No official portal URL is recorded for this scheme. "
            "Please search on the official government portal (myscheme.gov.in) or contact the department."
        )

    # Build steps from scheme application procedure or generic template
    steps: List[ApplicationStep] = []
    procedure = scheme.get("application_procedure", "")

    if procedure:
        # Parse numbered/bulleted steps from text
        lines = [l.strip() for l in procedure.split("\n") if l.strip() and len(l.strip()) > 10]
        for i, line in enumerate(lines[:8], 1):
            steps.append(ApplicationStep(
                step_number=i,
                title=f"Step {i}",
                description=line,
                is_completed=False,
                requires_official_visit=any(w in line.lower() for w in [
                    "office", "visit", "submit", "gram panchayat", "collector",
                    "bank", "post office", "centre", "center"
                ]),
                related_documents=[],
            ))
    else:
        # Generic roadmap template
        steps = [
            ApplicationStep(
                step_number=1,
                title="Check Eligibility",
                description=(
                    f"Review the official eligibility criteria for {scheme_name}. "
                    "Confirm all required conditions apply to you."
                ),
                is_completed=False,
                requires_official_visit=False,
                related_documents=[],
            ),
            ApplicationStep(
                step_number=2,
                title="Gather Required Documents",
                description=(
                    "Collect all required documents. "
                    "Ensure documents are current, legible and self-attested where required."
                ),
                is_completed=False,
                requires_official_visit=False,
                related_documents=[d["name"] if isinstance(d, dict) else d
                                   for d in scheme.get("required_documents", [])],
            ),
            ApplicationStep(
                step_number=3,
                title="Obtain Application Form",
                description=(
                    f"Download the application form from the official portal"
                    + (f": {official_portal}" if official_portal else "")
                    + ". Alternatively, collect the form from the designated government office."
                ),
                is_completed=False,
                requires_official_visit=not bool(official_portal),
                related_documents=[],
            ),
            ApplicationStep(
                step_number=4,
                title="Fill Application Form",
                description=(
                    "Complete the application form accurately. "
                    "Ensure all fields match your supporting documents exactly."
                ),
                is_completed=False,
                requires_official_visit=False,
                related_documents=[],
            ),
            ApplicationStep(
                step_number=5,
                title="Submit Application",
                description=(
                    f"Submit the completed form along with required documents "
                    + ("online via the official portal" if official_portal else "at the designated office")
                    + ". Retain a copy of the acknowledgement for your records."
                ),
                is_completed=False,
                requires_official_visit=not bool(official_portal),
                related_documents=[],
            ),
            ApplicationStep(
                step_number=6,
                title="Track Application Status",
                description=(
                    "After submission, track your application status "
                    + (f"on the official portal ({official_portal})" if official_portal else "by contacting the department")
                    + ". Keep your acknowledgement number ready."
                ),
                is_completed=False,
                requires_official_visit=False,
                related_documents=[],
            ),
        ]

    required_doc_names = [
        d["name"] if isinstance(d, dict) else d
        for d in scheme.get("required_documents", [])
    ]

    return ApplicationRoadmapState(
        scheme_id=scheme["id"],
        scheme_name=scheme_name,
        application_steps=steps,
        required_documents=required_doc_names,
        official_portal=official_portal,
        verified_deadline=deadline,
        warnings=warnings,
    )


@traceable(name="ApplicationGuidanceAgent", run_type="chain")
def run_application_guidance_agent(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """
    Agent 5: Application Guidance Agent
    Generates verified, step-by-step application roadmaps.
    """
    agent_start = datetime.now(timezone.utc)
    logger.info(f"[ApplicationGuidanceAgent] Starting for session {state.get('session_id')}")

    statuses = list(state.get("agent_statuses", []))
    statuses.append({
        "agent_name": "ApplicationGuidanceAgent",
        "status": "running",
        "started_at": agent_start.isoformat(),
        "completed_at": None,
        "output_summary": None,
        "execution_time_ms": None,
        "error": None,
    })

    try:
        candidates = state.get("candidate_schemes", [])
        eligibility_results = state.get("eligibility_results", [])
        profile = state.get("citizen_profile", {})

        eligible_scheme_ids = {
            r["scheme_id"] for r in eligibility_results
            if r["overall_status"] in ("ELIGIBLE", "POTENTIALLY_ELIGIBLE")
        }

        scheme_lookup = {s["id"]: s for s in SEED_SCHEMES}
        roadmaps = []

        for candidate in candidates:
            scheme_id = candidate.get("scheme_id", "")
            if scheme_id not in eligible_scheme_ids:
                continue
            scheme = scheme_lookup.get(scheme_id)
            if scheme:
                roadmap = build_roadmap(scheme, profile)
                roadmaps.append(roadmap)

        # LLM enrichment: highlight authority involvement or portal tips without inventing URLs/deadlines
        from app.core.config import settings as _cfg
        if roadmaps and not _cfg.WORKFLOW_FAST_MODE:
            llm_out = invoke_structured_llm(
                schema=GuidanceLLMOutput,
                system_prompt=(
                    "You are the Application Guidance Agent for AGSIS. "
                    "For each scheme_id, summarize in 1 concise sentence which government authority "
                    "verifies or approves the application, based ONLY on the provided steps and portal. "
                    f"Respond in language '{state.get('language', 'en')}'. "
                    "NEVER invent URLs or deadlines."
                ),
                user_prompt=str([
                    {
                        "scheme_id": rm["scheme_id"],
                        "scheme_name": rm["scheme_name"],
                        "official_portal": rm["official_portal"],
                        "steps_count": len(rm["application_steps"]),
                    }
                    for rm in roadmaps[:5]
                ]),
            )
            if llm_out and llm_out.scheme_notes:
                note_map = {n.scheme_id: n.authority_note for n in llm_out.scheme_notes}
                for rm in roadmaps:
                    if rm["scheme_id"] in note_map:
                        rm["warnings"].append(note_map[rm["scheme_id"]])

        agent_end = datetime.now(timezone.utc)
        exec_ms = int((agent_end - agent_start).total_seconds() * 1000)

        statuses[-1].update({
            "status": "completed",
            "completed_at": agent_end.isoformat(),
            "output_summary": f"Generated application roadmaps for {len(roadmaps)} schemes.",
            "execution_time_ms": exec_ms,
        })

        return {
            **state,
            "application_roadmaps": roadmaps,
            "current_agent": "ApplicationGuidanceAgent",
            "agent_statuses": statuses,
        }

    except Exception as e:
        logger.error(f"[ApplicationGuidanceAgent] Error: {e}", exc_info=True)
        statuses[-1].update({
            "status": "error",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        return {
            **state,
            "errors": state.get("errors", []) + [f"ApplicationGuidanceAgent failed: {str(e)}"],
            "agent_statuses": statuses,
            "application_roadmaps": [],
        }
