"""
AGSIS - Database-Backed Scheme Knowledge Base Service
Seeds verified schemes into SQLAlchemy DB, tracks source freshness,
and synchronizes records with ChromaDB.
"""
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.models import Scheme, SchemeSource
from app.services.scheme_seed import SEED_SCHEMES
from app.agents.verification import _check_source_freshness, _is_official_source

logger = logging.getLogger("agsis.services.scheme")


async def ensure_schemes_seeded(db: AsyncSession) -> int:
    """Seed verified schemes into the database if the schemes table is empty."""
    existing = await db.execute(select(Scheme.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return 0

    count = 0
    for s in SEED_SCHEMES:
        scheme = Scheme(
            id=s["id"],
            scheme_name=s["scheme_name"],
            scheme_name_mr=s.get("scheme_name_mr"),
            department=s.get("department"),
            administering_authority=s.get("administering_authority"),
            category=s.get("category", "other"),
            jurisdiction=s.get("jurisdiction", "central"),
            applicable_state=s.get("applicable_state", "all"),
            description=s.get("description"),
            benefits=s.get("benefits"),
            benefit_amount=s.get("benefit_amount"),
            benefit_amount_verified=s.get("benefit_amount_verified", False),
            target_beneficiaries=s.get("target_beneficiaries", []),
            eligibility_summary=s.get("eligibility_summary"),
            eligibility_rules=s.get("eligibility_rules", {}),
            application_procedure=s.get("application_procedure"),
            official_portal_url=s.get("official_portal_url"),
            application_deadline=s.get("application_deadline"),
            deadline_verified=s.get("deadline_verified", False),
            required_documents=s.get("required_documents", []),
            optional_documents=s.get("optional_documents", []),
            official_source_url=s.get("official_source_url"),
            source_title=s.get("source_title"),
            last_verified_date=s.get("last_verified_date"),
            verification_status=s.get("verification_status", "PENDING"),
            is_active=True,
        )
        db.add(scheme)
        if s.get("official_source_url"):
            db.add(SchemeSource(
                scheme_id=s["id"],
                source_url=s["official_source_url"],
                source_title=s.get("source_title") or s["scheme_name"],
                source_type="official_portal",
                is_official=_is_official_source(s["official_source_url"]),
                retrieved_at=s.get("last_verified_date"),
            ))
        count += 1

    await db.commit()
    logger.info(f"[SchemeService] Seeded {count} schemes into database.")
    return count


def serialize_scheme(s: Scheme) -> Dict[str, Any]:
    """Serialize a Scheme ORM row with source freshness and verification flags."""
    last_verified = s.last_verified_date
    is_fresh, freshness_warning = _check_source_freshness(last_verified)
    days_since_verified = None
    if last_verified is not None:
        lv = last_verified if last_verified.tzinfo else last_verified.replace(tzinfo=timezone.utc)
        days_since_verified = (datetime.now(timezone.utc) - lv).days

    return {
        "id": s.id,
        "scheme_name": s.scheme_name,
        "scheme_name_hi": s.scheme_name_hi,
        "scheme_name_mr": s.scheme_name_mr,
        "department": s.department,
        "administering_authority": s.administering_authority,
        "category": s.category,
        "jurisdiction": s.jurisdiction,
        "applicable_state": s.applicable_state,
        "description": s.description,
        "benefits": s.benefits,
        "benefit_amount": s.benefit_amount,
        "benefit_amount_verified": s.benefit_amount_verified,
        "target_beneficiaries": s.target_beneficiaries or [],
        "eligibility_summary": s.eligibility_summary,
        "eligibility_rules": s.eligibility_rules or {},
        "application_procedure": s.application_procedure,
        "official_portal_url": s.official_portal_url,
        "application_deadline": s.application_deadline,
        "deadline_verified": s.deadline_verified,
        "required_documents": s.required_documents or [],
        "optional_documents": s.optional_documents or [],
        "official_source_url": s.official_source_url,
        "source_title": s.source_title,
        "is_official_source": _is_official_source(s.official_source_url or ""),
        "last_verified_date": last_verified.isoformat() if last_verified else None,
        "days_since_verified": days_since_verified,
        "is_fresh": is_fresh,
        "freshness_warning": freshness_warning,
        "verification_status": s.verification_status,
        "is_active": s.is_active,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }


async def get_all_schemes_from_db(db: AsyncSession, active_only: bool = True) -> List[Dict[str, Any]]:
    """Fetch all schemes from the database."""
    await ensure_schemes_seeded(db)
    stmt = select(Scheme)
    if active_only:
        stmt = stmt.where(Scheme.is_active == True)
    result = await db.execute(stmt.order_by(Scheme.scheme_name))
    return [serialize_scheme(s) for s in result.scalars().all()]
