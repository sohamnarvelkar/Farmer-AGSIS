"""
AGSIS - SQLAlchemy Database Models
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    String, Text, Boolean, Integer, Float, DateTime,
    ForeignKey, JSON, Enum as SAEnum, Index
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
import enum


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


# ─────────────────────────── Enums ───────────────────────────

class OccupationEnum(str, enum.Enum):
    farmer = "farmer"
    marginal_farmer = "marginal_farmer"
    small_farmer = "small_farmer"
    tenant_farmer = "tenant_farmer"
    agricultural_labourer = "agricultural_labourer"
    dairy_livestock_farmer = "dairy_livestock_farmer"
    fisheries_farmer = "fisheries_farmer"
    horticulture_farmer = "horticulture_farmer"
    fpo_member = "fpo_member"
    other = "other"


class GenderEnum(str, enum.Enum):
    male = "male"
    female = "female"
    other = "other"
    prefer_not_to_say = "prefer_not_to_say"


class EducationEnum(str, enum.Enum):
    no_formal = "no_formal"
    primary = "primary"
    secondary = "secondary"
    higher_secondary = "higher_secondary"
    undergraduate = "undergraduate"
    postgraduate = "postgraduate"
    doctorate = "doctorate"
    vocational = "vocational"


class SchemeCategory(str, enum.Enum):
    income_support = "income_support"
    crop_insurance = "crop_insurance"
    credit_subsidy = "credit_subsidy"
    irrigation = "irrigation"
    mechanization = "mechanization"
    soil_inputs = "soil_inputs"
    solar_energy = "solar_energy"
    horticulture_livestock = "horticulture_livestock"
    market_storage = "market_storage"
    pension_security = "pension_security"
    agriculture = "agriculture"
    other = "other"


class JurisdictionEnum(str, enum.Enum):
    central = "central"
    state = "state"
    district = "district"


class EligibilityStatus(str, enum.Enum):
    eligible = "ELIGIBLE"
    potentially_eligible = "POTENTIALLY_ELIGIBLE"
    not_eligible = "NOT_ELIGIBLE"
    insufficient_info = "INSUFFICIENT_INFO"


class ConditionState(str, enum.Enum):
    satisfied = "SATISFIED"
    not_satisfied = "NOT_SATISFIED"
    unknown = "UNKNOWN"
    needs_interpretation = "NEEDS_INTERPRETATION"


class VerificationStatus(str, enum.Enum):
    verified = "VERIFIED"
    unverified = "UNVERIFIED"
    outdated = "OUTDATED"
    conflicting = "CONFLICTING"
    pending = "PENDING"


class DocumentStatus(str, enum.Enum):
    not_provided = "not_provided"
    uploaded = "uploaded"
    ocr_processing = "ocr_processing"
    text_extracted = "text_extracted"
    confirmed = "confirmed"
    rejected = "rejected"


# ─────────────────────────── Users ───────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    profile: Mapped[Optional["CitizenProfile"]] = relationship("CitizenProfile", back_populates="user", uselist=False)
    sessions: Mapped[list["UserSession"]] = relationship("UserSession", back_populates="user")
    assessments: Mapped[list["EligibilityAssessment"]] = relationship("EligibilityAssessment", back_populates="user")
    saved_schemes: Mapped[list["SavedScheme"]] = relationship("SavedScheme", back_populates="user")
    feedback: Mapped[list["Feedback"]] = relationship("Feedback", back_populates="user")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_data: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship("User", back_populates="sessions")


# ─────────────────────────── Citizen Profile ───────────────────────────

class CitizenProfile(Base):
    __tablename__ = "citizen_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    consent_given: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Location
    state: Mapped[Optional[str]] = mapped_column(String(100))
    district: Mapped[Optional[str]] = mapped_column(String(100))

    # Demographics
    age: Mapped[Optional[int]] = mapped_column(Integer)
    gender: Mapped[Optional[str]] = mapped_column(String(30))
    caste_category: Mapped[Optional[str]] = mapped_column(String(50))

    # Socioeconomic
    occupation: Mapped[Optional[str]] = mapped_column(String(50), default="farmer")
    annual_income: Mapped[Optional[float]] = mapped_column(Float)
    income_range: Mapped[Optional[str]] = mapped_column(String(50))
    education_level: Mapped[Optional[str]] = mapped_column(String(50))
    is_bpl: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_differently_abled: Mapped[Optional[bool]] = mapped_column(Boolean)

    # Farm & Agricultural Details
    farmer_category: Mapped[Optional[str]] = mapped_column(String(50))
    land_holding_acres: Mapped[Optional[float]] = mapped_column(Float)
    land_ownership_type: Mapped[Optional[str]] = mapped_column(String(50))
    primary_crops: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    irrigation_source: Mapped[Optional[str]] = mapped_column(String(50))
    livestock_type: Mapped[Optional[str]] = mapped_column(String(50))
    has_kcc: Mapped[Optional[bool]] = mapped_column(Boolean)
    has_soil_health_card: Mapped[Optional[bool]] = mapped_column(Boolean)
    has_pm_kisan_registration: Mapped[Optional[bool]] = mapped_column(Boolean)
    bank_account_aadhaar_seeded: Mapped[Optional[bool]] = mapped_column(Boolean)

    # Family
    family_size: Mapped[Optional[int]] = mapped_column(Integer)
    has_dependents: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_single_parent: Mapped[Optional[bool]] = mapped_column(Boolean)

    # Goals
    primary_goal: Mapped[Optional[str]] = mapped_column(Text)
    additional_context: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)

    # Profile status
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    missing_fields: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    validation_errors: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="profile")


# ─────────────────────────── Schemes ───────────────────────────

class Scheme(Base):
    __tablename__ = "schemes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_name: Mapped[str] = mapped_column(String(500), nullable=False)
    scheme_name_hi: Mapped[Optional[str]] = mapped_column(String(500))
    scheme_name_mr: Mapped[Optional[str]] = mapped_column(String(500))
    department: Mapped[Optional[str]] = mapped_column(String(300))
    administering_authority: Mapped[Optional[str]] = mapped_column(String(300))
    category: Mapped[str] = mapped_column(String(50), default="other")
    jurisdiction: Mapped[str] = mapped_column(String(20), default="central")
    applicable_state: Mapped[Optional[str]] = mapped_column(String(100))
    applicable_district: Mapped[Optional[str]] = mapped_column(String(100))

    # Description
    description: Mapped[Optional[str]] = mapped_column(Text)
    description_hi: Mapped[Optional[str]] = mapped_column(Text)
    description_mr: Mapped[Optional[str]] = mapped_column(Text)

    # Benefits
    benefits: Mapped[Optional[str]] = mapped_column(Text)
    benefit_amount: Mapped[Optional[float]] = mapped_column(Float)
    benefit_amount_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Target beneficiaries
    target_beneficiaries: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Structured eligibility
    eligibility_summary: Mapped[Optional[str]] = mapped_column(Text)
    eligibility_rules: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)

    # Application
    application_procedure: Mapped[Optional[str]] = mapped_column(Text)
    official_portal_url: Mapped[Optional[str]] = mapped_column(String(1000))
    contact_details: Mapped[Optional[str]] = mapped_column(Text)
    application_deadline: Mapped[Optional[str]] = mapped_column(String(200))
    deadline_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Required documents
    required_documents: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    optional_documents: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Source metadata
    official_source_url: Mapped[Optional[str]] = mapped_column(String(1000))
    source_title: Mapped[Optional[str]] = mapped_column(String(500))
    publication_date: Mapped[Optional[str]] = mapped_column(String(50))
    effective_date: Mapped[Optional[str]] = mapped_column(String(50))
    last_verified_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    verification_status: Mapped[str] = mapped_column(String(30), default="PENDING")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    eligibility_rules_list: Mapped[list["SchemeEligibilityRule"]] = relationship("SchemeEligibilityRule", back_populates="scheme")
    document_requirements: Mapped[list["SchemeDocument"]] = relationship("SchemeDocument", back_populates="scheme")
    sources: Mapped[list["SchemeSource"]] = relationship("SchemeSource", back_populates="scheme")
    assessments: Mapped[list["EligibilityAssessment"]] = relationship("EligibilityAssessment", back_populates="scheme")

    __table_args__ = (
        Index("ix_schemes_category", "category"),
        Index("ix_schemes_jurisdiction", "jurisdiction"),
        Index("ix_schemes_state", "applicable_state"),
    )


class SchemeEligibilityRule(Base):
    __tablename__ = "scheme_eligibility_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    rule_name: Mapped[str] = mapped_column(String(200))
    rule_type: Mapped[str] = mapped_column(String(50))  # age, income, occupation, education, state, custom
    operator: Mapped[Optional[str]] = mapped_column(String(20))  # lt, lte, gt, gte, eq, in, not_in
    value: Mapped[Optional[str]] = mapped_column(String(500))
    value_list: Mapped[Optional[list]] = mapped_column(JSON)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    source_reference: Mapped[Optional[str]] = mapped_column(Text)

    scheme: Mapped["Scheme"] = relationship("Scheme", back_populates="eligibility_rules_list")


class SchemeDocument(Base):
    __tablename__ = "scheme_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    document_name: Mapped[str] = mapped_column(String(300))
    document_name_hi: Mapped[Optional[str]] = mapped_column(String(300))
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    is_conditional: Mapped[bool] = mapped_column(Boolean, default=False)
    condition_description: Mapped[Optional[str]] = mapped_column(Text)
    accepted_formats: Mapped[Optional[list]] = mapped_column(JSON)

    scheme: Mapped["Scheme"] = relationship("Scheme", back_populates="document_requirements")


class SchemeSource(Base):
    __tablename__ = "scheme_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    source_url: Mapped[str] = mapped_column(String(1000))
    source_title: Mapped[Optional[str]] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(50))  # official_portal, gazette, circular
    is_official: Mapped[bool] = mapped_column(Boolean, default=False)
    excerpt: Mapped[Optional[str]] = mapped_column(Text)
    retrieved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    publication_date: Mapped[Optional[str]] = mapped_column(String(50))

    scheme: Mapped["Scheme"] = relationship("Scheme", back_populates="sources")


# ─────────────────────────── Assessments ───────────────────────────

class EligibilityAssessment(Base):
    __tablename__ = "eligibility_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    session_id: Mapped[Optional[str]] = mapped_column(String(36))
    overall_status: Mapped[str] = mapped_column(String(30), default="INSUFFICIENT_INFO")
    conditions_evaluated: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    missing_information: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    next_steps: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    warnings: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="assessments")
    scheme: Mapped["Scheme"] = relationship("Scheme", back_populates="assessments")


# ─────────────────────────── Documents ───────────────────────────

class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    scheme_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="SET NULL"))
    document_type: Mapped[Optional[str]] = mapped_column(String(200))
    original_filename: Mapped[str] = mapped_column(String(500))
    file_path: Mapped[str] = mapped_column(String(1000))  # temp path only
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="not_provided")
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    extracted_fields: Mapped[Optional[dict]] = mapped_column(JSON)
    ocr_confidence: Mapped[Optional[float]] = mapped_column(Float)
    user_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_fields: Mapped[Optional[dict]] = mapped_column(JSON)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # NOTE: Documents are retained only for the configured retention period
    # and must be treated as temporary data, never as authenticated identity proof.


# ─────────────────────────── Roadmaps ───────────────────────────

class ApplicationRoadmap(Base):
    __tablename__ = "application_roadmaps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    session_id: Mapped[Optional[str]] = mapped_column(String(36))
    steps: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    required_documents: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    official_portal: Mapped[Optional[str]] = mapped_column(String(1000))
    warnings: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    overall_progress: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# ─────────────────────────── Saved Schemes ───────────────────────────

class SavedScheme(Base):
    __tablename__ = "saved_schemes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    scheme_id: Mapped[str] = mapped_column(String(36), ForeignKey("schemes.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="saved_schemes")


# ─────────────────────────── Agent Logs ───────────────────────────

class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False)
    user_id: Mapped[Optional[str]] = mapped_column(String(36))
    agent_name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30))  # running, completed, error
    input_summary: Mapped[Optional[str]] = mapped_column(Text)  # NO personal data
    output_summary: Mapped[Optional[str]] = mapped_column(Text)  # NO personal data
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ─────────────────────────── Feedback ───────────────────────────

class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    session_id: Mapped[Optional[str]] = mapped_column(String(36))
    scheme_id: Mapped[Optional[str]] = mapped_column(String(36))
    rating: Mapped[Optional[int]] = mapped_column(Integer)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    feedback_type: Mapped[str] = mapped_column(String(50))  # eligibility, document, general, scheme_info
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[Optional["User"]] = relationship("User", back_populates="feedback")


# ─────────────────────────── Real-Time Activity Logs ───────────────────────────

class UserActivityLog(Base):
    __tablename__ = "user_activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    user_email: Mapped[Optional[str]] = mapped_column(String(255))
    user_role: Mapped[str] = mapped_column(String(20), default="citizen")  # citizen, demo, admin, anonymous
    action: Mapped[str] = mapped_column(String(100), index=True)
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(300))
    status_code: Mapped[int] = mapped_column(Integer, default=200)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
