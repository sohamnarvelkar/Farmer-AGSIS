"""AGSIS - OCR Document Analysis & Readiness Checklist Router"""
import logging
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.security import get_current_user_id
from app.database.session import get_db
from app.models.models import UploadedDocument, Scheme
from app.ocr.processor import process_document
from app.services.scheme_service import ensure_schemes_seeded, serialize_scheme

router = APIRouter(prefix="/documents", tags=["Document Intelligence"])
logger = logging.getLogger("agsis.api.documents")

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

OCR_DISCLAIMER = (
    "IMPORTANT NOTICE: OCR text extraction is for user convenience only. "
    "AGSIS does NOT authenticate documents, verify genuineness, or establish their legal validity. "
    "Uploaded files are processed in temporary storage and deleted immediately after extraction."
)


@router.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    scheme_id: Optional[str] = Form(None),
    document_type: Optional[str] = Form(None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Upload, validate, and analyze a PDF/JPG/JPEG/PNG document using PyMuPDF/Pillow/Tesseract."""
    if file.size and file.size > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed: {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    file_ext = Path(file.filename or "").suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file_ext}' not supported. Allowed: PDF, JPG, JPEG, PNG.",
        )

    temp_dir = Path(settings.TEMP_UPLOAD_DIR)
    temp_dir.mkdir(parents=True, exist_ok=True)

    doc_id = str(uuid.uuid4())
    temp_path = temp_dir / f"{doc_id}{file_ext}"

    try:
        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        if len(content) > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

        with open(temp_path, "wb") as f:
            f.write(content)

        logger.info(f"[DocumentAPI] Processing document {doc_id} ({file_ext}) for user {user_id[:8]}***")

        result = await process_document(
            file_path=str(temp_path),
            file_ext=file_ext,
            document_type=document_type,
        )

        expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.DOCUMENT_RETENTION_HOURS)
        status_val = result.get("status", "text_extracted")
        if status_val == "extraction_failed":
            status_val = "uploaded"

        # Persist metadata & extracted text (never raw file or Aadhaar numbers)
        db_doc = UploadedDocument(
            id=doc_id,
            user_id=user_id,
            scheme_id=scheme_id or None,
            document_type=document_type or "Supporting Document",
            original_filename=file.filename or f"upload{file_ext}",
            file_path="[deleted_after_ocr]",
            file_size=len(content),
            mime_type=file.content_type,
            status=status_val,
            extracted_text=result.get("extracted_text", ""),
            extracted_fields=result.get("extracted_fields", {}),
            ocr_confidence=result.get("confidence"),
            user_confirmed=False,
            expires_at=expires_at,
        )
        db.add(db_doc)
        await db.commit()

        return {
            "document_id": doc_id,
            "scheme_id": scheme_id,
            "document_type": document_type,
            "status": status_val,
            "original_filename": file.filename,
            "file_size": len(content),
            "page_count": result.get("page_count", 1),
            "extracted_text": result.get("extracted_text", ""),
            "extracted_fields": result.get("extracted_fields", {}),
            "ocr_confidence": result.get("confidence"),
            "needs_clearer_upload": result.get("needs_clearer_upload", False),
            "warnings": result.get("warnings", []),
            "expires_at": expires_at.isoformat(),
            "disclaimer": OCR_DISCLAIMER,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DocumentAPI] Error processing document: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Document processing error: {str(e)}")
    finally:
        try:
            if temp_path.exists():
                temp_path.unlink()
        except Exception:
            pass


@router.get("/checklist/{scheme_id}")
async def get_scheme_document_checklist(
    scheme_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Return scheme-specific document checklist merged with user's uploaded/confirmed documents."""
    await ensure_schemes_seeded(db)
    s_res = await db.execute(select(Scheme).where(Scheme.id == scheme_id))
    scheme = s_res.scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")

    serialized = serialize_scheme(scheme)

    u_res = await db.execute(
        select(UploadedDocument)
        .where(UploadedDocument.user_id == user_id, UploadedDocument.scheme_id == scheme_id)
        .order_by(UploadedDocument.created_at.desc())
    )
    uploads = u_res.scalars().all()
    upload_by_type = {}
    for up in uploads:
        if up.document_type and up.document_type not in upload_by_type:
            upload_by_type[up.document_type] = up

    def _build_item(doc_def, is_mandatory_default: bool):
        name = doc_def["name"] if isinstance(doc_def, dict) else str(doc_def)
        desc = doc_def.get("description", "") if isinstance(doc_def, dict) else ""
        is_mandatory = doc_def.get("is_mandatory", is_mandatory_default) if isinstance(doc_def, dict) else is_mandatory_default
        is_conditional = doc_def.get("is_conditional", False) if isinstance(doc_def, dict) else False
        matched = upload_by_type.get(name)
        return {
            "document_name": name,
            "description": desc,
            "is_mandatory": is_mandatory,
            "is_conditional": is_conditional,
            "status": matched.status if matched else "not_provided",
            "document_id": matched.id if matched else None,
            "original_filename": matched.original_filename if matched else None,
            "ocr_confidence": matched.ocr_confidence if matched else None,
            "extracted_text": matched.extracted_text if matched else None,
            "extracted_fields": matched.extracted_fields if matched else None,
            "confirmed_fields": matched.confirmed_fields if matched else None,
            "user_confirmed": matched.user_confirmed if matched else False,
        }

    required_items = [_build_item(d, True) for d in (serialized.get("required_documents") or [])]
    optional_items = [_build_item(d, False) for d in (serialized.get("optional_documents") or [])]

    return {
        "scheme_id": scheme_id,
        "scheme_name": serialized["scheme_name"],
        "required_documents": required_items,
        "optional_documents": optional_items,
        "disclaimer": OCR_DISCLAIMER,
    }


@router.get("/{document_id}")
async def get_document_info(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve document analysis status (enforces user ownership)."""
    res = await db.execute(select(UploadedDocument).where(UploadedDocument.id == document_id))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.user_id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to document")

    return {
        "document_id": doc.id,
        "scheme_id": doc.scheme_id,
        "document_type": doc.document_type,
        "original_filename": doc.original_filename,
        "status": doc.status,
        "ocr_confidence": doc.ocr_confidence,
        "extracted_text": doc.extracted_text,
        "extracted_fields": doc.extracted_fields,
        "confirmed_fields": doc.confirmed_fields,
        "user_confirmed": doc.user_confirmed,
        "retention_policy": f"Auto-expires after {settings.DOCUMENT_RETENTION_HOURS} hours",
        "disclaimer": OCR_DISCLAIMER,
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Explicitly delete uploaded document record (enforces user ownership)."""
    res = await db.execute(select(UploadedDocument).where(UploadedDocument.id == document_id))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.user_id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to document")

    await db.delete(doc)
    await db.commit()
    logger.info(f"[DocumentAPI] Deleted document record {document_id}")
    return {"message": f"Document {document_id} and extracted data deleted"}


@router.post("/{document_id}/confirm")
async def confirm_document(
    document_id: str,
    confirmed_fields: dict,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Citizen confirms or edits OCR-extracted fields."""
    res = await db.execute(select(UploadedDocument).where(UploadedDocument.id == document_id))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.user_id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to document")

    doc.confirmed_fields = confirmed_fields
    doc.user_confirmed = True
    doc.status = "confirmed"
    await db.commit()
    await db.refresh(doc)

    return {
        "document_id": doc.id,
        "status": doc.status,
        "confirmed_fields": doc.confirmed_fields,
        "user_confirmed": True,
        "message": "Document fields confirmed by citizen.",
        "disclaimer": OCR_DISCLAIMER,
    }
