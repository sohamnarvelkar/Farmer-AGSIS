"""AGSIS - Eligibility Assessment Router"""
import logging
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.models import CitizenProfile, EligibilityAssessment
from app.schemas.schemas import EligibilityRequest, EligibilityResponse, SchemeEligibilityResult
from app.core.security import get_current_user_id
from app.agents.eligibility_assessment import assess_scheme_eligibility
from app.services.scheme_seed import SCHEME_LOOKUP, SEED_SCHEMES

router = APIRouter(prefix="/eligibility", tags=["Eligibility"])
logger = logging.getLogger("agsis.api.eligibility")

_assessments_store: dict = {}


@router.post("/assess", response_model=EligibilityResponse)
async def assess_eligibility(
    request: EligibilityRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Run deterministic eligibility evaluation on requested schemes."""
    # Retrieve profile
    profile = {}
    if request.profile_override:
        profile = request.profile_override
    else:
        result = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
        db_p = result.scalar_one_or_none()
        if db_p:
            profile = {
                "state": db_p.state,
                "age": db_p.age,
                "occupation": db_p.occupation,
                "annual_income": db_p.annual_income,
                "income_range": db_p.income_range,
                "education_level": db_p.education_level,
                "gender": db_p.gender,
                "is_bpl": db_p.is_bpl,
                "caste_category": db_p.caste_category,
            }

    results = []
    for sid in request.scheme_ids:
        scheme = SCHEME_LOOKUP.get(sid)
        if scheme:
            res = assess_scheme_eligibility(scheme, profile)
            results.append(res)

    assessment_id = str(uuid.uuid4())
    resp = EligibilityResponse(
        assessment_id=assessment_id,
        results=results,
    )
    _assessments_store[assessment_id] = resp.model_dump()
    return resp


@router.get("/{assessment_id}", response_model=dict)
async def get_assessment(assessment_id: str, user_id: str = Depends(get_current_user_id)):
    """Retrieve saved eligibility assessment by ID."""
    assessment = _assessments_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return assessment
