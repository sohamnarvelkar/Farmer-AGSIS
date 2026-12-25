"""AGSIS - Authentication Router"""
import logging
from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database.session import get_db
from app.models.models import User, CitizenProfile
from app.schemas.schemas import UserRegister, UserLogin, DemoLoginRequest, TokenResponse, UserOut
from app.core.security import hash_password, verify_password, create_access_token, get_current_user_id
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger("agsis.api.auth")


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    # Check if email exists
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email.strip().lower(),
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
    )
    db.add(user)
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")

    token = create_access_token({"sub": user.id, "email": user.email})
    logger.info(f"New user registered: {user.id}")
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_admin=user.is_admin,
        is_demo=user.is_demo,
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email.strip().lower()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    if user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts must sign in via Admin Login.",
        )

    expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS) if data.remember_me else None
    token = create_access_token({"sub": user.id, "email": user.email, "is_admin": False}, expires_delta=expires)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_admin=False,
        is_demo=user.is_demo,
    )


@router.post("/admin/register", response_model=TokenResponse, status_code=201)
async def admin_register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new administrator account."""
    email_clean = data.email.strip().lower()
    result = await db.execute(select(User).where(User.email == email_clean))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    admin_user = User(
        email=email_clean,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        is_admin=True,
        is_active=True,
    )
    db.add(admin_user)
    try:
        await db.commit()
        await db.refresh(admin_user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")

    token = create_access_token({"sub": admin_user.id, "email": admin_user.email, "is_admin": True})
    logger.info(f"New admin registered: {admin_user.id}")
    return TokenResponse(
        access_token=token,
        user_id=admin_user.id,
        email=admin_user.email,
        full_name=admin_user.full_name,
        is_admin=True,
        is_demo=False,
    )


@router.post("/admin/login", response_model=TokenResponse)
async def admin_login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Dedicated login endpoint for administrators."""
    result = await db.execute(select(User).where(User.email == data.email.strip().lower()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Admin account is inactive")
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required. Please use the citizen login.",
        )

    expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS) if data.remember_me else None
    token = create_access_token({"sub": user.id, "email": user.email, "is_admin": True}, expires_delta=expires)
    logger.info(f"Admin logged in: {user.id}")
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_admin=True,
        is_demo=False,
    )


@router.post("/demo", response_model=TokenResponse)
async def demo_login(
    req: Optional[DemoLoginRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Demo mode login for hackathon judges — supports 'citizen' and restricted 'admin' demo roles."""
    if not settings.DEMO_MODE_ENABLED:
        raise HTTPException(status_code=404, detail="Demo mode not enabled")

    role = (req.role if req else "citizen").lower()
    if role == "admin":
        demo_email = settings.DEMO_ADMIN_EMAIL
        demo_password = settings.DEMO_ADMIN_PASSWORD
        demo_name = "Demo Admin (Read-Only)"
        is_admin = True
    else:
        demo_email = settings.DEMO_USER_EMAIL
        demo_password = settings.DEMO_USER_PASSWORD
        demo_name = "Ramesh Patil (Demo Farmer)"
        is_admin = False

    result = await db.execute(select(User).where(User.email == demo_email))
    demo_user = result.scalar_one_or_none()

    if not demo_user:
        demo_user = User(
            email=demo_email,
            hashed_password=hash_password(demo_password),
            full_name=demo_name,
            is_admin=is_admin,
            is_demo=True,
        )
        db.add(demo_user)
        try:
            await db.commit()
            await db.refresh(demo_user)
        except IntegrityError:
            await db.rollback()
            res2 = await db.execute(select(User).where(User.email == demo_email))
            demo_user = res2.scalar_one()
    elif demo_user.is_admin != is_admin or not demo_user.is_demo or demo_user.full_name != demo_name:
        demo_user.is_admin = is_admin
        demo_user.is_demo = True
        demo_user.full_name = demo_name
        await db.commit()

    # Seed sample farmer profile for Farmer Demo so dashboard/workflow work immediately
    if not is_admin:
        prof_res = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == demo_user.id))
        existing_prof = prof_res.scalar_one_or_none()
        if not existing_prof:
            db.add(CitizenProfile(
                user_id=demo_user.id,
                consent_given=True,
                state="maharashtra",
                district="bhandara",
                age=38,
                gender="male",
                caste_category="OBC",
                occupation="small_farmer",
                annual_income=120000,
                income_range="1l_1.5l",
                education_level="secondary",
                is_bpl=False,
                is_differently_abled=False,
                family_size=4,
                farmer_category="small",
                land_holding_acres=3.5,
                land_ownership_type="owned",
                primary_crops=["rice", "wheat", "pulses"],
                irrigation_source="rainfed",
                livestock_type="dairy_cattle",
                has_kcc=False,
                has_soil_health_card=False,
                has_pm_kisan_registration=True,
                bank_account_aadhaar_seeded=True,
                primary_goal="Find crop insurance, solar pump subsidy, micro-irrigation, and income support for my 3.5-acre farm in Maharashtra",
                completion_percentage=100.0,
                missing_fields=[],
            ))
            await db.commit()
        else:
            if existing_prof.occupation not in ("farmer", "small_farmer", "marginal_farmer"):
                existing_prof.occupation = "small_farmer"
                existing_prof.age = 38
                existing_prof.caste_category = "OBC"
                existing_prof.annual_income = 120000
                existing_prof.farmer_category = "small"
                existing_prof.land_holding_acres = 3.5
                existing_prof.land_ownership_type = "owned"
                existing_prof.primary_crops = ["rice", "wheat", "pulses"]
                existing_prof.irrigation_source = "rainfed"
                existing_prof.livestock_type = "dairy_cattle"
                existing_prof.has_pm_kisan_registration = True
                existing_prof.bank_account_aadhaar_seeded = True
                existing_prof.primary_goal = "Find crop insurance, solar pump subsidy, micro-irrigation, and income support for my 3.5-acre farm in Maharashtra"
                await db.commit()

    token = create_access_token({
        "sub": demo_user.id,
        "email": demo_user.email,
        "is_admin": is_admin,
        "is_demo": True,
    })
    return TokenResponse(
        access_token=token,
        user_id=demo_user.id,
        email=demo_user.email,
        full_name=demo_user.full_name,
        is_admin=is_admin,
        is_demo=True,
    )


@router.post("/logout")
async def logout(user_id: str = Depends(get_current_user_id)):
    """Logout current user session."""
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserOut)
async def get_me(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
