"""AGSIS - Pydantic schemas for API requests and responses"""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


# ─── Auth ───────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: str = Field(min_length=3)
    password: str
    remember_me: bool = False


class DemoLoginRequest(BaseModel):
    role: str = Field(default="citizen", pattern="^(citizen|admin)$")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: Optional[str]
    is_admin: bool
    is_demo: bool


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    full_name: Optional[str]
    is_admin: bool
    is_demo: bool
    preferred_language: str
    created_at: datetime


# ─── Profile ────────────────────────────────────────────────────

class ProfileCreate(BaseModel):
    state: Optional[str] = None
    district: Optional[str] = None
    age: Optional[int] = Field(None, ge=1, le=120)
    gender: Optional[str] = None
    caste_category: Optional[str] = None
    occupation: Optional[str] = "farmer"
    annual_income: Optional[float] = Field(None, ge=0)
    income_range: Optional[str] = None
    education_level: Optional[str] = None
    is_bpl: Optional[bool] = None
    is_differently_abled: Optional[bool] = None
    family_size: Optional[int] = Field(None, ge=1)
    has_dependents: Optional[bool] = None
    is_single_parent: Optional[bool] = None
    # Farmer & Agricultural Profile
    farmer_category: Optional[str] = None
    land_holding_acres: Optional[float] = Field(None, ge=0)
    land_ownership_type: Optional[str] = None
    primary_crops: Optional[List[str]] = None
    irrigation_source: Optional[str] = None
    livestock_type: Optional[str] = None
    has_kcc: Optional[bool] = None
    has_soil_health_card: Optional[bool] = None
    has_pm_kisan_registration: Optional[bool] = None
    bank_account_aadhaar_seeded: Optional[bool] = None
    primary_goal: Optional[str] = None
    additional_context: Optional[dict] = None
    consent_given: bool = False


class ProfileOut(ProfileCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    completion_percentage: float
    missing_fields: List[str]
    validation_errors: List[str]
    consent_given: bool
    consent_timestamp: Optional[datetime]
    created_at: datetime
    updated_at: datetime


# ─── Scheme ─────────────────────────────────────────────────────

class SchemeBase(BaseModel):
    scheme_name: str
    department: Optional[str] = None
    category: str = "other"
    jurisdiction: str = "central"
    applicable_state: Optional[str] = None
    description: Optional[str] = None
    benefits: Optional[str] = None
    target_beneficiaries: Optional[List[str]] = None
    eligibility_summary: Optional[str] = None
    official_portal_url: Optional[str] = None
    required_documents: Optional[List[Any]] = None
    official_source_url: Optional[str] = None


class SchemeCreate(SchemeBase):
    eligibility_rules: Optional[dict] = None
    application_procedure: Optional[str] = None


class SchemeOut(SchemeBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    administering_authority: Optional[str]
    benefit_amount: Optional[float]
    benefit_amount_verified: bool
    eligibility_rules: Optional[dict]
    verification_status: str
    last_verified_date: Optional[datetime]
    source_title: Optional[str]
    created_at: datetime


class SchemeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    scheme_name: str
    department: Optional[str]
    category: str
    jurisdiction: str
    applicable_state: Optional[str]
    description: Optional[str]
    target_beneficiaries: Optional[List[str]]
    verification_status: str


# ─── Eligibility ────────────────────────────────────────────────

class EligibilityRequest(BaseModel):
    scheme_ids: List[str]
    profile_override: Optional[dict] = None  # for demo mode


class ConditionResult(BaseModel):
    condition: str
    state: str  # SATISFIED, NOT_SATISFIED, UNKNOWN, NEEDS_INTERPRETATION
    profile_value: Optional[Any] = None
    required_value: Optional[Any] = None
    explanation: str
    evidence_reference: Optional[str] = None


class SchemeEligibilityResult(BaseModel):
    scheme_id: str
    scheme_name: str
    overall_status: str
    conditions: List[ConditionResult]
    missing_information: List[str]
    next_steps: List[str]
    warnings: List[str]


class EligibilityResponse(BaseModel):
    assessment_id: str
    results: List[SchemeEligibilityResult]
    disclaimer: str = (
        "This is an indicative assessment based on the information you provided. "
        "Final eligibility and benefit approval rests solely with the concerned government authority."
    )


# ─── Documents ──────────────────────────────────────────────────

class DocumentAnalysisResult(BaseModel):
    document_id: str
    status: str
    extracted_text: Optional[str]
    extracted_fields: Optional[dict]
    ocr_confidence: Optional[float]
    warnings: List[str]
    disclaimer: str = (
        "OCR text extraction is for convenience only. "
        "This does not authenticate the document or establish its legal validity."
    )


class DocumentConfirm(BaseModel):
    confirmed_fields: dict


# ─── Agent Workflow ──────────────────────────────────────────────

class WorkflowRequest(BaseModel):
    profile: Optional[dict] = None
    scheme_ids: Optional[List[str]] = None
    query: Optional[str] = None
    language: str = "en"
    demo_mode: bool = False


class AgentStatus(BaseModel):
    agent_name: str
    status: str  # pending, running, completed, error
    output_summary: Optional[str] = None
    execution_time_ms: Optional[int] = None


class WorkflowResponse(BaseModel):
    session_id: str
    agent_statuses: List[AgentStatus]
    candidate_schemes: List[dict]
    eligibility_results: List[dict]
    document_requirements: List[dict]
    application_roadmaps: List[dict]
    verification_results: dict
    final_response: str
    warnings: List[str]
    disclaimer: str = (
        "AGSIS provides AI-assisted guidance only. "
        "All eligibility determinations and benefit approvals are made exclusively by the concerned government authority."
    )


# ─── Chat ────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str  # user / assistant
    content: str
    language: str = "en"
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    language: str
    session_id: str
    sources: List[dict] = []
    suggested_schemes: List[Any] = []
    disclaimer: Optional[str] = None


# ─── RAG / Knowledge Base ────────────────────────────────────────

class IngestRequest(BaseModel):
    scheme_ids: Optional[List[str]] = None  # None = ingest all
    force_rebuild: bool = False


class IngestStatus(BaseModel):
    status: str
    total_schemes: int
    indexed_schemes: int
    errors: List[str]


# ─── Misc ────────────────────────────────────────────────────────

class RoadmapTaskUpdate(BaseModel):
    completed: bool


class SavedSchemeCreate(BaseModel):
    scheme_id: str


class FeedbackCreate(BaseModel):
    scheme_id: Optional[str] = None
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = None
    feedback_type: str = "general"


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    per_page: int
    pages: int
