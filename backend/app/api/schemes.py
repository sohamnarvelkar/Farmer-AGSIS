"""AGSIS - Scheme Router (Database-Backed)"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.models import Scheme
from app.core.security import get_optional_user_id
from app.services.scheme_service import get_all_schemes_from_db, serialize_scheme, ensure_schemes_seeded

router = APIRouter(prefix="/schemes", tags=["Schemes"])
logger = logging.getLogger("agsis.api.schemes")


@router.post("/recommend", response_model=dict)
async def recommend_schemes(
    profile_data: dict,
    user_id: Optional[str] = Depends(get_optional_user_id),
):
    """Recommend schemes based on given citizen profile attributes."""
    from app.agents.scheme_discovery import _chroma_discovery, _fallback_scheme_discovery
    candidates = _chroma_discovery(profile_data)
    if not candidates:
        candidates = _fallback_scheme_discovery(profile_data)
    return {
        "candidate_schemes": candidates,
        "count": len(candidates),
        "disclaimer": "These are candidate recommendations based on indicative profile attributes.",
    }


@router.get("", response_model=dict)
async def list_schemes(
    q: Optional[str] = Query(None, description="Search query"),
    category: Optional[str] = Query(None),
    jurisdiction: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    user_id: Optional[str] = Depends(get_optional_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all active schemes from the database with optional filters and freshness status."""
    schemes = await get_all_schemes_from_db(db, active_only=True)

    if q:
        q_lower = q.lower()
        schemes = [
            s for s in schemes
            if q_lower in s["scheme_name"].lower()
            or q_lower in (s.get("description") or "").lower()
            or q_lower in (s.get("benefits") or "").lower()
            or any(q_lower in t.lower() for t in s.get("target_beneficiaries", []))
        ]
    if category:
        schemes = [s for s in schemes if s.get("category") == category]
    if jurisdiction:
        schemes = [s for s in schemes if s.get("jurisdiction") == jurisdiction]
    if state:
        schemes = [
            s for s in schemes
            if s.get("applicable_state") in ("all", state, None)
            or s.get("jurisdiction") == "central"
        ]

    total = len(schemes)
    start = (page - 1) * per_page
    items = schemes[start:start + per_page]

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
    }


@router.get("/{scheme_id}", response_model=dict)
async def get_scheme(
    scheme_id: str,
    user_id: Optional[str] = Depends(get_optional_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed scheme information from the database including source freshness."""
    await ensure_schemes_seeded(db)
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")
    return serialize_scheme(scheme)
