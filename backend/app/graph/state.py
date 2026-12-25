"""
AGSIS - LangGraph Shared State Schema
All agents read/write to this TypedDict state.
"""
from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime


class CitizenProfileState(TypedDict, total=False):
    state: Optional[str]
    district: Optional[str]
    age: Optional[int]
    gender: Optional[str]
    occupation: Optional[str]
    annual_income: Optional[float]
    income_range: Optional[str]
    education_level: Optional[str]
    caste_category: Optional[str]
    is_bpl: Optional[bool]
    is_differently_abled: Optional[bool]
    family_size: Optional[int]
    farmer_category: Optional[str]
    land_holding_acres: Optional[float]
    land_ownership_type: Optional[str]
    primary_crops: Optional[List[str]]
    irrigation_source: Optional[str]
    livestock_type: Optional[str]
    has_kcc: Optional[bool]
    has_soil_health_card: Optional[bool]
    has_pm_kisan_registration: Optional[bool]
    bank_account_aadhaar_seeded: Optional[bool]
    primary_goal: Optional[str]
    additional_context: Optional[dict]


class AgentStatusEntry(TypedDict):
    agent_name: str
    status: str          # pending / running / completed / error
    started_at: Optional[str]
    completed_at: Optional[str]
    output_summary: Optional[str]
    execution_time_ms: Optional[int]
    error: Optional[str]


class ConditionResult(TypedDict):
    condition: str
    state: str           # SATISFIED / NOT_SATISFIED / UNKNOWN / NEEDS_INTERPRETATION
    profile_value: Any
    required_value: Any
    explanation: str
    evidence_reference: Optional[str]


class SchemeEligibilityResult(TypedDict):
    scheme_id: str
    scheme_name: str
    overall_status: str  # ELIGIBLE / POTENTIALLY_ELIGIBLE / NOT_ELIGIBLE / INSUFFICIENT_INFO
    conditions: List[ConditionResult]
    missing_information: List[str]
    next_steps: List[str]
    warnings: List[str]


class CandidateScheme(TypedDict):
    scheme_id: str
    scheme_name: str
    relevance_score: float
    category: str
    retrieved_evidence: List[str]
    source_references: List[str]


class DocumentRequirement(TypedDict):
    scheme_id: str
    scheme_name: str
    required_documents: List[Dict[str, Any]]
    optional_documents: List[Dict[str, Any]]
    document_statuses: Dict[str, str]


class ApplicationStep(TypedDict):
    step_number: int
    title: str
    description: str
    is_completed: bool
    requires_official_visit: bool
    related_documents: List[str]


class ApplicationRoadmapState(TypedDict):
    scheme_id: str
    scheme_name: str
    application_steps: List[ApplicationStep]
    required_documents: List[str]
    official_portal: Optional[str]
    verified_deadline: Optional[str]
    warnings: List[str]


class VerificationResult(TypedDict):
    verification_status: str  # VERIFIED / VERIFIED_WITH_WARNINGS / UNVERIFIED / FAILED
    verified_claims: List[str]
    unsupported_claims: List[str]
    source_warnings: List[str]
    conflicts: List[str]
    final_response_approved: bool
    reviewer_notes: List[str]


class AGSISWorkflowState(TypedDict, total=False):
    # Session
    session_id: str
    user_id: Optional[str]
    language: str
    is_demo: bool

    # Profiling
    citizen_profile: CitizenProfileState
    consent_given: bool
    missing_fields: List[str]
    validation_errors: List[str]
    profile_confidence_notes: List[str]
    profile_complete: bool

    # Follow-up
    follow_up_questions: List[str]
    follow_up_answers: Dict[str, str]
    follow_up_count: int

    # Scheme discovery
    candidate_schemes: List[CandidateScheme]
    discovery_query: str
    total_schemes_searched: int

    # Eligibility
    eligibility_results: List[SchemeEligibilityResult]

    # Document intelligence
    document_requirements: List[DocumentRequirement]
    uploaded_document_observations: List[Dict[str, Any]]

    # Application guidance
    application_roadmaps: List[ApplicationRoadmapState]

    # Verification
    verification_result: Optional[VerificationResult]
    verification_retries: int

    # Agent execution tracking
    agent_statuses: List[AgentStatusEntry]
    current_agent: str
    trace_id: Optional[str]

    # Final output
    final_response: str
    warnings: List[str]
    errors: List[str]

    # Routing
    workflow_complete: bool
    needs_revision: bool
