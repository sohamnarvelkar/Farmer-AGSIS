"""
AGSIS - Agent 6: Verification Agent
Quality-control layer: verifies claims against retrieved evidence.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import List
from pydantic import BaseModel, Field
from langsmith import traceable

from app.graph.state import AGSISWorkflowState, VerificationResult
from app.core.llm import invoke_structured_llm
from app.core.i18n import msg

logger = logging.getLogger("agsis.agents.verification")


class VerificationAuditLLMOutput(BaseModel):
    """Structured LLM audit output for Verification Agent."""
    approved: bool = True
    audit_note: str = ""
    flagged_concerns: List[str] = Field(default_factory=list)

OFFICIAL_DOMAIN_ALLOWLIST = {
    "myscheme.gov.in",
    "india.gov.in",
    "nic.in",
    "gov.in",
    "maharashtra.gov.in",
    "mahadbt.maharashtra.gov.in",
    "krishi.maharashtra.gov.in",
    "nsmny.mahait.org",
    "mahapocra.gov.in",
    "dbt.mahapocra.gov.in",
    "pmkisan.gov.in",
    "pmfby.gov.in",
    "pmksy.gov.in",
    "pmkusum.mnre.gov.in",
    "agricoop.nic.in",
    "agriculture.gov.in",
    "agrimachinery.nic.in",
    "soilhealth.dac.gov.in",
    "maandhan.in",
    "jansamarth.in",
    "pgsindia-ncof.gov.in",
    "jaivikkheti.in",
    "enam.gov.in",
    "agristack.gov.in",
    "dbtbharat.gov.in",
    "pfms.nic.in",
}

FRESHNESS_THRESHOLD_DAYS = 180  # 6 months
CRITICAL_FIELDS = ["benefit_amount", "official_portal_url", "application_deadline", "eligibility_conditions"]


def _is_official_source(url: str) -> bool:
    """Check if URL is from an approved official source domain."""
    if not url:
        return False
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.lower()
        # Check exact match or subdomain match
        for official in OFFICIAL_DOMAIN_ALLOWLIST:
            if domain == official or domain.endswith(f".{official}"):
                return True
        return False
    except Exception:
        return False


def _check_source_freshness(last_verified_date) -> tuple:
    """Check if source is sufficiently fresh. Returns (is_fresh, warning_msg)."""
    if last_verified_date is None:
        return False, "Source verification date unknown. Information may be outdated."

    if isinstance(last_verified_date, str):
        try:
            last_verified_date = datetime.fromisoformat(last_verified_date.replace("Z", "+00:00"))
        except ValueError:
            return False, "Could not parse source verification date."

    now = datetime.now(timezone.utc)
    if last_verified_date.tzinfo is None:
        last_verified_date = last_verified_date.replace(tzinfo=timezone.utc)

    age_days = (now - last_verified_date).days
    if age_days > FRESHNESS_THRESHOLD_DAYS:
        return False, f"Source was last verified {age_days} days ago (>{FRESHNESS_THRESHOLD_DAYS} days). Information may have changed."
    return True, ""


def verify_scheme_claims(state: AGSISWorkflowState) -> VerificationResult:
    """
    Verify the generated output against the retrieved evidence.
    """
    from app.services.scheme_seed import SEED_SCHEMES
    scheme_lookup = {s["id"]: s for s in SEED_SCHEMES}

    verified_claims = []
    unsupported_claims = []
    source_warnings = []
    conflicts = []
    reviewer_notes = []

    eligibility_results = state.get("eligibility_results", [])
    roadmaps = state.get("application_roadmaps", [])
    candidate_schemes = state.get("candidate_schemes", [])

    # 1. Verify source authenticity for all candidate schemes
    for candidate in candidate_schemes:
        scheme_id = candidate.get("scheme_id", "")
        scheme = scheme_lookup.get(scheme_id)
        if not scheme:
            source_warnings.append(
                f"Scheme '{candidate.get('scheme_name', scheme_id)}' not found in verified knowledge base."
            )
            continue

        source_url = scheme.get("official_source_url", "")
        if _is_official_source(source_url):
            verified_claims.append(f"Source verified for '{scheme['scheme_name']}': {source_url}")
        elif source_url:
            source_warnings.append(
                f"Source for '{scheme['scheme_name']}' ({source_url}) is not on the official domain allowlist. "
                "Information should be cross-checked."
            )
        else:
            source_warnings.append(
                f"No official source URL recorded for '{scheme['scheme_name']}'. "
                "Cannot verify authenticity."
            )

        # 2. Freshness check
        is_fresh, freshness_warning = _check_source_freshness(scheme.get("last_verified_date"))
        if not is_fresh:
            source_warnings.append(f"'{scheme['scheme_name']}': {freshness_warning}")
        else:
            verified_claims.append(f"'{scheme['scheme_name']}' information is recent.")

        # 3. Benefit amount verification
        benefit_amount = scheme.get("benefit_amount")
        benefit_verified = scheme.get("benefit_amount_verified", False)
        if benefit_amount and not benefit_verified:
            unsupported_claims.append(
                f"Benefit amount ₹{benefit_amount:,.0f} for '{scheme['scheme_name']}' "
                "has not been independently verified against official sources."
            )

        # 4. Deadline verification
        deadline = scheme.get("application_deadline")
        deadline_verified = scheme.get("deadline_verified", False)
        if deadline and not deadline_verified:
            unsupported_claims.append(
                f"Application deadline '{deadline}' for '{scheme['scheme_name']}' "
                "is not marked as officially verified. Do not rely on this date."
            )

        # 5. Portal URL check
        portal = scheme.get("official_portal_url", "")
        if portal and not _is_official_source(portal):
            source_warnings.append(
                f"Portal URL for '{scheme['scheme_name']}' ({portal}) "
                "could not be confirmed as an official government domain."
            )

    # 6. Check eligibility results for unsupported assumptions
    for result in eligibility_results:
        for condition in result.get("conditions", []):
            if condition["state"] == "SATISFIED" and not condition.get("evidence_reference"):
                reviewer_notes.append(
                    f"'{result['scheme_name']}' — condition '{condition['condition']}' "
                    "marked SATISFIED without a source evidence reference."
                )

    # 7. Final approval decision
    critical_unsupported = [u for u in unsupported_claims if any(f in u.lower() for f in ["benefit amount", "deadline"])]
    has_critical_issues = len(critical_unsupported) > 2 or len(source_warnings) > len(candidate_schemes)

    if not unsupported_claims and not source_warnings:
        verification_status = "VERIFIED"
        final_approved = True
    elif unsupported_claims or source_warnings:
        verification_status = "VERIFIED_WITH_WARNINGS"
        final_approved = True  # Approved with warnings attached
    else:
        verification_status = "UNVERIFIED"
        final_approved = False

    # Mandatory disclaimer
    reviewer_notes.append(
        "MANDATORY DISCLAIMER: All eligibility assessments, benefit information and "
        "application guidance provided by AGSIS are indicative and AI-assisted only. "
        "Final eligibility determination and benefit approval rest solely with the "
        "concerned government authority."
    )

    return VerificationResult(
        verification_status=verification_status,
        verified_claims=verified_claims,
        unsupported_claims=unsupported_claims,
        source_warnings=source_warnings,
        conflicts=conflicts,
        final_response_approved=final_approved,
        reviewer_notes=reviewer_notes,
    )


@traceable(name="VerificationAgent", run_type="chain")
def run_verification_agent(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """
    Agent 6: Verification Agent
    Quality-control layer for the entire workflow output.
    """
    agent_start = datetime.now(timezone.utc)
    logger.info(f"[VerificationAgent] Starting for session {state.get('session_id')}")

    statuses = list(state.get("agent_statuses", []))
    statuses.append({
        "agent_name": "VerificationAgent",
        "status": "running",
        "started_at": agent_start.isoformat(),
        "completed_at": None,
        "output_summary": None,
        "execution_time_ms": None,
        "error": None,
    })

    try:
        verification_result = verify_scheme_claims(state)

        agent_end = datetime.now(timezone.utc)
        exec_ms = int((agent_end - agent_start).total_seconds() * 1000)

        statuses[-1].update({
            "status": "completed",
            "completed_at": agent_end.isoformat(),
            "output_summary": (
                f"Verification status: {verification_result['verification_status']}. "
                f"Verified claims: {len(verification_result['verified_claims'])}. "
                f"Unsupported: {len(verification_result['unsupported_claims'])}. "
                f"Warnings: {len(verification_result['source_warnings'])}. "
                f"Approved: {verification_result['final_response_approved']}."
            ),
            "execution_time_ms": exec_ms,
        })

        # Compile all warnings
        all_warnings = list(state.get("warnings", []))
        all_warnings.extend(verification_result.get("source_warnings", []))
        all_warnings.extend([f"⚠ {c}" for c in verification_result.get("unsupported_claims", [])])

        # Generate final response summary
        eligible_count = len([
            r for r in state.get("eligibility_results", [])
            if r["overall_status"] == "ELIGIBLE"
        ])
        potential_count = len([
            r for r in state.get("eligibility_results", [])
            if r["overall_status"] == "POTENTIALLY_ELIGIBLE"
        ])

        lang = state.get("language", "en")
        final_response = msg(
            lang,
            "final_summary",
            total=len(state.get("candidate_schemes", [])),
            eligible=eligible_count,
            potential=potential_count,
            vstatus=verification_result["verification_status"],
        )

        # LLM quality-control audit of final response (skipped in fast mode for sub-second execution)
        from app.core.config import settings as _cfg
        audit = None if _cfg.WORKFLOW_FAST_MODE else invoke_structured_llm(
            schema=VerificationAuditLLMOutput,
            system_prompt=(
                "You are the Verification Agent (Quality Control) for AGSIS. "
                "Audit the final summary to ensure it does NOT promise guaranteed approval, "
                "does NOT fabricate deadlines or benefit amounts, and accurately reflects the verification status. "
                f"Respond in language '{lang}'."
            ),
            user_prompt=(
                f"Final summary: {final_response}\n"
                f"Verified claims count: {len(verification_result['verified_claims'])}\n"
                f"Unsupported claims: {verification_result['unsupported_claims']}\n"
                f"Source warnings: {verification_result['source_warnings']}"
            ),
        )
        if audit:
            if audit.audit_note:
                verification_result["reviewer_notes"].append(f"LLM Audit: {audit.audit_note}")
            if audit.flagged_concerns:
                verification_result["source_warnings"].extend(audit.flagged_concerns)
            if not audit.approved:
                verification_result["final_response_approved"] = False

        return {
            **state,
            "verification_result": verification_result,
            "final_response": final_response,
            "warnings": all_warnings,
            "workflow_complete": True,
            "current_agent": "VerificationAgent",
            "agent_statuses": statuses,
        }

    except Exception as e:
        logger.error(f"[VerificationAgent] Error: {e}", exc_info=True)
        statuses[-1].update({
            "status": "error",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        return {
            **state,
            "errors": state.get("errors", []) + [f"VerificationAgent failed: {str(e)}"],
            "agent_statuses": statuses,
            "workflow_complete": True,
            "verification_result": {
                "verification_status": "FAILED",
                "verified_claims": [],
                "unsupported_claims": ["Verification could not be completed due to an error."],
                "source_warnings": [],
                "conflicts": [],
                "final_response_approved": False,
                "reviewer_notes": [str(e)],
            },
        }
