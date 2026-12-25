"""AGSIS - Profile Router"""
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.models import CitizenProfile
from app.schemas.schemas import ProfileCreate, ProfileOut
from app.core.security import get_current_user_id
from app.agents.citizen_profiling import calculate_completion, identify_missing_fields, normalize_profile

router = APIRouter(prefix="/profile", tags=["Profile"])
logger = logging.getLogger("agsis.api.profile")


@router.post("", response_model=ProfileOut, status_code=201)
async def create_profile(
    data: ProfileCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    if not data.consent_given:
        raise HTTPException(status_code=400, detail="Consent must be given before creating a profile")

    result = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Profile already exists. Use PUT to update.")

    profile_dict = data.model_dump(exclude={"consent_given"})
    normalized = normalize_profile(profile_dict)
    missing = identify_missing_fields(normalized)
    completion = calculate_completion(normalized)

    profile = CitizenProfile(
        user_id=user_id,
        consent_given=True,
        consent_timestamp=datetime.now(timezone.utc),
        missing_fields=missing,
        validation_errors=[],
        completion_percentage=completion,
        **{k: v for k, v in normalized.items() if hasattr(CitizenProfile, k)},
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.get("", response_model=ProfileOut)
async def get_profile(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Create one first.")
    return profile


@router.put("", response_model=ProfileOut)
async def update_profile(
    data: ProfileCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Create one first.")

    profile_dict = data.model_dump(exclude_none=True, exclude={"consent_given"})
    normalized = normalize_profile(profile_dict)
    missing = identify_missing_fields(normalized)
    completion = calculate_completion(normalized)

    for key, value in normalized.items():
        if hasattr(profile, key):
            setattr(profile, key, value)

    profile.missing_fields = missing
    profile.completion_percentage = completion
    if data.consent_given:
        profile.consent_given = True
        profile.consent_timestamp = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(profile)
    return profile
