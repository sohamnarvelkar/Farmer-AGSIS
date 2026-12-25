"""
AGSIS - Agent 4: Document Intelligence Agent
Retrieves document requirements and processes OCR-extracted text.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from langsmith import traceable

from app.graph.state import AGSISWorkflowState, DocumentRequirement
from app.services.scheme_seed import SEED_SCHEMES
from app.core.llm import invoke_structured_llm
from app.core.i18n import msg

logger = logging.getLogger("agsis.agents.document")


class DocumentGuidanceLLMOutput(BaseModel):
    """Structured LLM output for Document Intelligence Agent."""
    preparation_tips: List[str] = Field(default_factory=list)


DOCUMENT_DISCLAIMER = (
    "IMPORTANT: OCR text extraction is provided for convenience only. "
    "This system does NOT authenticate documents or establish their legal validity. "
    "Uploaded documents are stored temporarily and deleted after the session. "
    "They must NOT be treated as verified identity proof."
)


def get_document_requirements(scheme: dict) -> DocumentRequirement:
    """Extract document requirements from a scheme."""
    required_docs = []
    for doc in scheme.get("required_documents", []):
        if isinstance(doc, dict):
            required_docs.append(doc)
        elif isinstance(doc, str):
            required_docs.append({
                "name": doc,
                "description": "",
                "is_mandatory": True,
                "is_conditional": False,
                "accepted_formats": ["pdf", "jpg", "jpeg", "png"],
            })

    optional_docs = []
    for doc in scheme.get("optional_documents", []):
        if isinstance(doc, dict):
            optional_docs.append(doc)
        elif isinstance(doc, str):
            optional_docs.append({
                "name": doc,
                "description": "",
                "is_mandatory": False,
                "is_conditional": False,
                "accepted_formats": ["pdf", "jpg", "jpeg", "png"],
            })

    return DocumentRequirement(
        scheme_id=scheme["id"],
        scheme_name=scheme["scheme_name"],
        required_documents=required_docs,
        optional_documents=optional_docs,
        document_statuses={doc["name"]: "not_provided" for doc in required_docs + optional_docs},
    )


@traceable(name="DocumentIntelligenceAgent", run_type="chain")
def run_document_intelligence_agent(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """
    Agent 4: Document Intelligence Agent
    Assembles document checklists for all relevant schemes.
    """
    agent_start = datetime.now(timezone.utc)
    logger.info(f"[DocumentIntelligenceAgent] Starting for session {state.get('session_id')}")

    statuses = list(state.get("agent_statuses", []))
    statuses.append({
        "agent_name": "DocumentIntelligenceAgent",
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

        # Only provide document requirements for eligible or potentially eligible schemes
        eligible_scheme_ids = {
            r["scheme_id"] for r in eligibility_results
            if r["overall_status"] in ("ELIGIBLE", "POTENTIALLY_ELIGIBLE")
        }

        scheme_lookup = {s["id"]: s for s in SEED_SCHEMES}

        document_requirements = []
        for candidate in candidates:
            scheme_id = candidate.get("scheme_id", "")
            if scheme_id not in eligible_scheme_ids:
                continue
            scheme = scheme_lookup.get(scheme_id)
            if scheme:
                doc_req = get_document_requirements(scheme)
                document_requirements.append(doc_req)

        # LLM enrichment: concise document preparation tips
        from app.core.config import settings as _cfg
        extra_warnings = [msg(state.get("language", "en"), "disclaimer_document")]
        if document_requirements and not _cfg.WORKFLOW_FAST_MODE:
            llm_out = invoke_structured_llm(
                schema=DocumentGuidanceLLMOutput,
                system_prompt=(
                    "You are the Document Intelligence Agent for AGSIS. "
                    "Provide up to 2 practical, accurate preparation tips for the listed required documents "
                    f"in language '{state.get('language', 'en')}'. "
                    "Never claim documents are legally valid or authenticated."
                ),
                user_prompt=str([
                    {"scheme": dr["scheme_name"], "docs": [d["name"] for d in dr["required_documents"]]}
                    for dr in document_requirements[:4]
                ]),
            )
            if llm_out and llm_out.preparation_tips:
                extra_warnings.extend(llm_out.preparation_tips[:2])

        agent_end = datetime.now(timezone.utc)
        exec_ms = int((agent_end - agent_start).total_seconds() * 1000)

        total_docs = sum(
            len(dr["required_documents"]) + len(dr["optional_documents"])
            for dr in document_requirements
        )

        statuses[-1].update({
            "status": "completed",
            "completed_at": agent_end.isoformat(),
            "output_summary": (
                f"Generated document checklists for {len(document_requirements)} schemes. "
                f"Total documents: {total_docs}."
            ),
            "execution_time_ms": exec_ms,
        })

        return {
            **state,
            "document_requirements": document_requirements,
            "current_agent": "DocumentIntelligenceAgent",
            "agent_statuses": statuses,
            "warnings": state.get("warnings", []) + extra_warnings,
        }

    except Exception as e:
        logger.error(f"[DocumentIntelligenceAgent] Error: {e}", exc_info=True)
        statuses[-1].update({
            "status": "error",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        return {
            **state,
            "errors": state.get("errors", []) + [f"DocumentIntelligenceAgent failed: {str(e)}"],
            "agent_statuses": statuses,
            "document_requirements": [],
        }
