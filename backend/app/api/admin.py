"""AGSIS - Admin & Knowledge Base Management Router"""
import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.database.session import get_db
from app.models.models import (
    Scheme, SchemeSource, User, CitizenProfile,
    UploadedDocument, EligibilityAssessment, ApplicationRoadmap, UserActivityLog
)
from app.schemas.schemas import SchemeCreate, IngestRequest
from app.core.config import settings
from app.core.security import get_current_user_id
from app.rag.ingestor import (
    ingest_schemes,
    ingest_official_document,
    extract_text_from_pdf_bytes,
    extract_text_from_url,
    autonomously_extract_scheme_info,
    delete_scheme_vectors,
    get_collection_status,
)
from app.rag.retriever import retrieve_scheme_evidence, generate_evidence_backed_answer
from app.services.scheme_service import get_all_schemes_from_db, serialize_scheme, ensure_schemes_seeded
from app.agents.verification import _is_official_source

router = APIRouter(prefix="/admin", tags=["Admin & Knowledge Base"])
logger = logging.getLogger("agsis.api.admin")


class UrlIngestRequest(BaseModel):
    scheme_id: Optional[str] = None
    source_url: str
    source_title: Optional[str] = None
    auto_update_scheme: bool = True


class RagQueryRequest(BaseModel):
    query: str
    state: Optional[str] = None
    category: Optional[str] = None
    jurisdiction: Optional[str] = None
    language: str = "en"
    top_k: int = 5


async def verify_admin(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")
    return user


async def verify_full_admin(user: User = Depends(verify_admin)):
    """Blocks destructive/write operations when signed in as Demo Admin."""
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo Admin mode is read-only. Modifying or deleting records is disabled in demo mode.",
        )
    return user


@router.get("/schemes", response_model=dict)
async def list_admin_schemes(
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all schemes with verification & freshness metadata."""
    schemes = await get_all_schemes_from_db(db, active_only=False)
    stale_count = sum(1 for s in schemes if not s.get("is_fresh", False))
    verified_count = sum(1 for s in schemes if s.get("verification_status") == "VERIFIED")
    return {
        "items": schemes,
        "total": len(schemes),
        "verified_count": verified_count,
        "stale_count": stale_count,
    }


@router.post("/schemes", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_scheme(
    scheme_data: SchemeCreate,
    user: User = Depends(verify_full_admin),
    db: AsyncSession = Depends(get_db),
):
    """Add a new scheme to the database and index it in ChromaDB."""
    await ensure_schemes_seeded(db)
    scheme_id = f"SCHEME-{str(uuid.uuid4())[:8].upper()}"
    now = datetime.now(timezone.utc)
    is_official = _is_official_source(scheme_data.official_source_url or "")

    scheme = Scheme(
        id=scheme_id,
        scheme_name=scheme_data.scheme_name,
        department=scheme_data.department,
        category=scheme_data.category,
        jurisdiction=scheme_data.jurisdiction,
        applicable_state=scheme_data.applicable_state or "all",
        description=scheme_data.description,
        benefits=scheme_data.benefits,
        target_beneficiaries=scheme_data.target_beneficiaries or [],
        eligibility_summary=scheme_data.eligibility_summary,
        eligibility_rules=scheme_data.eligibility_rules or {},
        application_procedure=scheme_data.application_procedure,
        official_portal_url=scheme_data.official_portal_url,
        required_documents=scheme_data.required_documents or [],
        official_source_url=scheme_data.official_source_url,
        source_title=scheme_data.scheme_name,
        last_verified_date=now if is_official else None,
        verification_status="VERIFIED" if is_official else "PENDING",
        is_active=True,
    )
    db.add(scheme)
    if scheme_data.official_source_url:
        db.add(SchemeSource(
            scheme_id=scheme_id,
            source_url=scheme_data.official_source_url,
            source_title=scheme_data.scheme_name,
            source_type="official_portal",
            is_official=is_official,
            retrieved_at=now,
        ))
    await db.commit()
    await db.refresh(scheme)

    serialized = serialize_scheme(scheme)
    await ingest_schemes([serialized], force_rebuild=False)
    logger.info(f"Admin {user.email} created scheme {scheme_id}")
    return {"message": "Scheme added and indexed", "scheme": serialized}


@router.put("/schemes/{scheme_id}", response_model=dict)
async def update_scheme(
    scheme_id: str,
    scheme_data: SchemeCreate,
    user: User = Depends(verify_full_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update a scheme in the database and re-index it in ChromaDB."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")

    for field, val in scheme_data.model_dump(exclude_unset=True).items():
        if hasattr(scheme, field):
            setattr(scheme, field, val)
    await db.commit()
    await db.refresh(scheme)

    serialized = serialize_scheme(scheme)
    await ingest_schemes([serialized], force_rebuild=False)
    return {"message": f"Scheme {scheme_id} updated and re-indexed", "scheme": serialized}


@router.post("/schemes/{scheme_id}/verify", response_model=dict)
async def verify_scheme(
    scheme_id: str,
    user: User = Depends(verify_full_admin),
    db: AsyncSession = Depends(get_db),
):
    """Mark a scheme source as verified and refresh its last_verified_date."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")

    scheme.verification_status = "VERIFIED"
    scheme.last_verified_date = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(scheme)

    serialized = serialize_scheme(scheme)
    await ingest_schemes([serialized], force_rebuild=False)
    return {"message": f"Scheme {scheme_id} marked VERIFIED", "scheme": serialized}


@router.delete("/schemes/{scheme_id}", response_model=dict)
async def delete_scheme(
    scheme_id: str,
    user: User = Depends(verify_full_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a scheme from the database and remove its vectors from ChromaDB."""
    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")

    await db.delete(scheme)
    await db.commit()
    delete_scheme_vectors(scheme_id)
    return {"message": f"Scheme {scheme_id} deleted from database and vector index"}


@router.post("/knowledge-base/upload-pdf", response_model=dict)
async def upload_official_pdf(
    scheme_id: str = Form(...),
    source_url: str = Form(""),
    source_title: str = Form(""),
    file: UploadFile = File(...),
    user: User = Depends(verify_full_admin),
    db: AsyncSession = Depends(get_db),
):
    """Extract text from an official scheme PDF (PyMuPDF), clean, chunk, and index into ChromaDB."""
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported for knowledge base ingestion")

    result = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = result.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")

    pdf_bytes = await file.read()
    extracted = extract_text_from_pdf_bytes(pdf_bytes)
    if not extracted["text"]:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    ingest_res = await ingest_official_document(
        scheme=serialize_scheme(scheme),
        extracted_text=extracted["text"],
        source_url=source_url or scheme.official_source_url or "",
        source_title=source_title or extracted["title"] or file.filename or scheme.scheme_name,
        section_name="official_pdf",
    )
    return {
        "message": "Official PDF extracted, chunked, and indexed into ChromaDB",
        "page_count": extracted["page_count"],
        "char_count": extracted["char_count"],
        "text_preview": extracted["text"][:600],
        **ingest_res,
    }


@router.post("/knowledge-base/ingest-url", response_model=dict)
async def ingest_official_url(
    req: UrlIngestRequest,
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Fetch an external official webpage or remote PDF URL, verify domain,
    autonomously extract structured scheme info, update/create the Scheme record,
    and index chunks into ChromaDB.
    """
    if not _is_official_source(req.source_url):
        raise HTTPException(
            status_code=400,
            detail="URL is not on the approved official government domain allowlist (*.gov.in, *.nic.in, etc.)",
        )

    try:
        extracted = await extract_text_from_url(req.source_url)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not fetch external URL ({req.source_url}): {exc}",
        )
    extracted_info = autonomously_extract_scheme_info(
        extracted["text"],
        source_url=extracted["url"],
        title=req.source_title or extracted["title"],
    )
    now = datetime.now(timezone.utc)

    scheme = None
    if req.scheme_id and req.scheme_id.upper() != "AUTO":
        result = await db.execute(select(Scheme).where(Scheme.id == req.scheme_id))
        scheme = result.scalar_one_or_none()
        if not scheme:
            raise HTTPException(status_code=404, detail=f"Scheme '{req.scheme_id}' not found")
        if req.auto_update_scheme:
            if not scheme.benefits and extracted_info.get("benefits"):
                scheme.benefits = extracted_info["benefits"]
            if not scheme.eligibility_summary and extracted_info.get("eligibility_summary"):
                scheme.eligibility_summary = extracted_info["eligibility_summary"]
            if not scheme.required_documents and extracted_info.get("required_documents"):
                scheme.required_documents = extracted_info["required_documents"]
            scheme.official_source_url = extracted["url"]
            scheme.last_verified_date = now
            scheme.verification_status = "VERIFIED"
            await db.commit()
            await db.refresh(scheme)
    else:
        await ensure_schemes_seeded(db)
        new_id = f"SCHEME-{str(uuid.uuid4())[:8].upper()}"
        scheme = Scheme(
            id=new_id,
            scheme_name=extracted_info["scheme_name"],
            category=extracted_info["category"],
            jurisdiction=extracted_info["jurisdiction"],
            applicable_state=extracted_info["applicable_state"],
            description=extracted_info["description"],
            benefits=extracted_info["benefits"],
            eligibility_summary=extracted_info["eligibility_summary"],
            required_documents=extracted_info["required_documents"],
            official_portal_url=extracted_info["official_portal_url"],
            official_source_url=extracted["url"],
            source_title=req.source_title or extracted["title"],
            last_verified_date=now,
            verification_status="VERIFIED",
            is_active=True,
        )
        db.add(scheme)
        await db.commit()
        await db.refresh(scheme)

    serialized = serialize_scheme(scheme)
    ingest_res = await ingest_official_document(
        scheme=serialized,
        extracted_text=extracted["text"],
        source_url=extracted["url"],
        source_title=req.source_title or extracted["title"],
        section_name="official_web",
    )
    return {
        "message": "External official website fetched, information autonomously extracted, and indexed into ChromaDB",
        "char_count": extracted["char_count"],
        "content_type": extracted.get("content_type", "html"),
        "text_preview": extracted["text"][:600],
        "extracted_links": extracted.get("extracted_links", []),
        "extracted_info": extracted_info,
        "scheme_id": serialized["id"],
        "scheme_name": serialized["scheme_name"],
        **ingest_res,
    }


@router.post("/knowledge-base/sync-official-sources", response_model=dict)
async def sync_official_sources(
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Autonomously fetch external official websites for stored schemes,
    extract updated guidelines, refresh verification dates, and index into ChromaDB.
    """
    result = await db.execute(select(Scheme).where(Scheme.is_active == True))
    schemes = result.scalars().all()
    synced = []
    errors = []

    for scheme in schemes:
        target_url = scheme.official_source_url or scheme.official_portal_url
        if not target_url or not _is_official_source(target_url):
            continue
        try:
            extracted = await extract_text_from_url(target_url)
            info = autonomously_extract_scheme_info(
                extracted["text"],
                source_url=extracted["url"],
                title=extracted["title"],
            )
            scheme.last_verified_date = datetime.now(timezone.utc)
            scheme.verification_status = "VERIFIED"
            if not scheme.benefits and info.get("benefits"):
                scheme.benefits = info["benefits"]
            if not scheme.eligibility_summary and info.get("eligibility_summary"):
                scheme.eligibility_summary = info["eligibility_summary"]
            if not scheme.required_documents and info.get("required_documents"):
                scheme.required_documents = info["required_documents"]
            await db.commit()
            ingest_res = await ingest_official_document(
                scheme=serialize_scheme(scheme),
                extracted_text=extracted["text"],
                source_url=extracted["url"],
                source_title=extracted["title"],
                section_name="official_sync",
            )
            synced.append({
                "scheme_id": scheme.id,
                "url": extracted["url"],
                "chunks_indexed": ingest_res.get("chunks_indexed", 0),
                "detected_documents": len(info.get("required_documents", [])),
            })
        except Exception as exc:
            errors.append({"scheme_id": scheme.id, "url": target_url, "error": str(exc)})

    return {
        "message": f"Autonomous sync complete: {len(synced)} scheme(s) updated from external websites.",
        "synced_count": len(synced),
        "error_count": len(errors),
        "synced": synced,
        "errors": errors,
    }


@router.post("/knowledge-base/ingest", response_model=dict)
async def trigger_ingestion(
    request: IngestRequest = IngestRequest(),
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """Rebuild or update ChromaDB vector embeddings from all database scheme records."""
    schemes = await get_all_schemes_from_db(db, active_only=True)
    if request.scheme_ids:
        schemes = [s for s in schemes if s["id"] in request.scheme_ids]
    result = await ingest_schemes(schemes=schemes, force_rebuild=request.force_rebuild)
    return result


@router.post("/knowledge-base/query", response_model=dict)
async def query_knowledge_base(
    req: RagQueryRequest,
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """Run metadata-filtered semantic retrieval and return an evidence-backed response."""
    status_info = get_collection_status()
    if status_info.get("document_count", 0) == 0:
        schemes = await get_all_schemes_from_db(db, active_only=True)
        if schemes:
            await ingest_schemes(schemes=schemes, force_rebuild=True)

    chunks = retrieve_scheme_evidence(
        query=req.query,
        state=req.state,
        category=req.category,
        jurisdiction=req.jurisdiction,
        top_k=req.top_k,
    )
    answer_payload = generate_evidence_backed_answer(
        query=req.query,
        retrieved_chunks=chunks,
        language=req.language,
    )
    return {
        "query": req.query,
        "filters": {"state": req.state, "category": req.category, "jurisdiction": req.jurisdiction},
        "retrieved_chunks": chunks,
        **answer_payload,
    }


@router.get("/knowledge-base/status", response_model=dict)
async def knowledge_base_status(
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get vector collection index statistics and DB freshness overview."""
    schemes = await get_all_schemes_from_db(db, active_only=True)
    stale_schemes = [s["id"] for s in schemes if not s.get("is_fresh", False)]
    return {
        **get_collection_status(),
        "database_schemes": len(schemes),
        "stale_scheme_count": len(stale_schemes),
        "stale_scheme_ids": stale_schemes,
    }


@router.get("/analytics", response_model=dict)
async def get_realtime_analytics(
    user: User = Depends(verify_admin),
    db: AsyncSession = Depends(get_db),
):
    """Real-time user usage metrics and recent action feed for Admin Dashboard."""
    now = datetime.now(timezone.utc)
    last_24h = now - timedelta(hours=24)
    last_1h = now - timedelta(hours=1)

    non_admin_action_filters = [
        ~UserActivityLog.user_role.in_(["admin", "demo_admin"]),
        ~UserActivityLog.action.in_(["ADMIN_LOGIN", "ADMIN_REGISTER", "ADMIN_SCHEME_ACTION", "ADMIN_KB_ACTION"]),
        ~UserActivityLog.path.startswith("/api/admin"),
    ]

    total_users = (await db.execute(
        select(func.count(User.id)).where(User.is_admin == False)
    )).scalar() or 0
    total_profiles = (await db.execute(
        select(func.count(CitizenProfile.id)).join(User, User.id == CitizenProfile.user_id).where(User.is_admin == False)
    )).scalar() or 0
    total_documents = (await db.execute(select(func.count(UploadedDocument.id)))).scalar() or 0
    confirmed_documents = (await db.execute(
        select(func.count(UploadedDocument.id)).where(UploadedDocument.user_confirmed == True)
    )).scalar() or 0
    total_assessments = (await db.execute(select(func.count(EligibilityAssessment.id)))).scalar() or 0
    total_roadmaps = (await db.execute(select(func.count(ApplicationRoadmap.id)))).scalar() or 0
    total_actions = (await db.execute(
        select(func.count(UserActivityLog.id)).where(*non_admin_action_filters)
    )).scalar() or 0
    actions_last_hour = (await db.execute(
        select(func.count(UserActivityLog.id)).where(
            UserActivityLog.created_at >= last_1h,
            *non_admin_action_filters,
        )
    )).scalar() or 0
    active_users_24h = (await db.execute(
        select(func.count(func.distinct(UserActivityLog.user_id))).where(
            UserActivityLog.created_at >= last_24h,
            UserActivityLog.user_id.isnot(None),
            *non_admin_action_filters,
        )
    )).scalar() or 0

    # Action breakdown (users only)
    breakdown_rows = (await db.execute(
        select(UserActivityLog.action, func.count(UserActivityLog.id).label("cnt"))
        .where(*non_admin_action_filters)
        .group_by(UserActivityLog.action)
        .order_by(desc("cnt"))
        .limit(8)
    )).all()
    action_breakdown = [{"action": r[0], "count": r[1]} for r in breakdown_rows]

    # Recent actions (newest 30, users only)
    recent_logs = (await db.execute(
        select(UserActivityLog)
        .where(*non_admin_action_filters)
        .order_by(desc(UserActivityLog.created_at))
        .limit(30)
    )).scalars().all()
    recent_actions = [
        {
            "id": log.id,
            "user_id": log.user_id,
            "user_email": log.user_email or "Guest / Anonymous",
            "user_role": log.user_role,
            "action": log.action,
            "method": log.method,
            "path": log.path,
            "status_code": log.status_code,
            "duration_ms": log.duration_ms,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in recent_logs
    ]

    # Recent non-admin users with full stored citizen profile data
    users_rows = (await db.execute(
        select(User, CitizenProfile)
        .outerjoin(CitizenProfile, CitizenProfile.user_id == User.id)
        .where(User.is_admin == False)
        .order_by(desc(User.created_at))
        .limit(25)
    )).all()
    recent_users = [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": "demo" if u.is_demo else "citizen",
            "profile_completion": round((prof.completion_percentage if prof else 0.0) or 0.0, 0),
            "profile": {
                "state": prof.state,
                "district": prof.district,
                "age": prof.age,
                "gender": prof.gender,
                "occupation": prof.occupation,
                "caste_category": prof.caste_category,
                "annual_income": prof.annual_income,
                "income_range": prof.income_range,
                "education_level": prof.education_level,
                "is_bpl": prof.is_bpl,
                "primary_goal": prof.primary_goal,
            } if prof else None,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u, prof in users_rows
    ]

    return {
        "generated_at": now.isoformat(),
        "summary": {
            "total_users": total_users,
            "active_users_24h": active_users_24h,
            "total_profiles": total_profiles,
            "total_documents": total_documents,
            "confirmed_documents": confirmed_documents,
            "total_assessments": total_assessments,
            "total_roadmaps": total_roadmaps,
            "total_actions": total_actions,
            "actions_last_hour": actions_last_hour,
        },
        "action_breakdown": action_breakdown,
        "recent_actions": recent_actions,
        "recent_users": recent_users,
    }
