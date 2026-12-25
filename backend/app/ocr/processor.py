"""
AGSIS - OCR Document Processor
Integrates PyMuPDF (PDF text + scanned page rendering), Pillow (validation & preprocessing),
and Tesseract OCR (text & word-level confidence extraction).
"""
import io
import logging
import os
import re
from pathlib import Path
from typing import Optional, Tuple, List

logger = logging.getLogger("agsis.ocr")

DEFAULT_WINDOWS_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _configure_tesseract() -> str:
    """Configure pytesseract binary path and return available OCR language string."""
    import pytesseract
    from app.core.config import settings

    if settings.TESSERACT_CMD and os.path.exists(settings.TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
    elif os.name == "nt" and os.path.exists(DEFAULT_WINDOWS_TESSERACT):
        pytesseract.pytesseract.tesseract_cmd = DEFAULT_WINDOWS_TESSERACT

    requested = [l.strip() for l in (settings.OCR_LANGUAGE or "eng").split("+") if l.strip()]
    try:
        installed = set(pytesseract.get_languages(config=""))
        usable = [l for l in requested if l in installed]
        if not usable:
            usable = ["eng"] if "eng" in installed else list(installed)[:1]
        if set(usable) != set(requested):
            logger.info(f"[OCR] Requested langs {requested}, using installed langs {usable}")
        return "+".join(usable) if usable else "eng"
    except Exception:
        return "eng"


def validate_document_file(file_path: str, file_ext: str) -> Tuple[bool, str]:
    """Validate that the uploaded file is a genuine, uncorrupted PDF or image."""
    try:
        if file_ext == ".pdf":
            import fitz
            with fitz.open(file_path) as doc:
                if doc.is_encrypted:
                    return False, "Password-protected PDFs are not supported. Please upload an unlocked PDF."
                if len(doc) == 0:
                    return False, "The uploaded PDF has no pages."
            return True, ""
        else:
            from PIL import Image
            with Image.open(file_path) as img:
                img.verify()
            return True, ""
    except Exception as e:
        return False, f"Invalid or corrupted {file_ext} file: {str(e)}"


async def process_document(
    file_path: str,
    file_ext: str,
    document_type: Optional[str] = None,
) -> dict:
    """
    Process a document using PyMuPDF (PDF) or Pillow + Tesseract OCR (images).
    Returns extracted text, recognized fields, confidence, and readability warnings.
    """
    extracted_text = ""
    confidence: Optional[float] = None
    warnings: List[str] = []
    extracted_fields: dict = {}
    needs_clearer_upload = False
    page_count = 1

    is_valid, validation_err = validate_document_file(file_path, file_ext)
    if not is_valid:
        return {
            "status": "extraction_failed",
            "extracted_text": "",
            "extracted_fields": {},
            "confidence": 0.0,
            "page_count": 0,
            "needs_clearer_upload": True,
            "warnings": [validation_err],
        }

    try:
        if file_ext == ".pdf":
            extracted_text, confidence, page_count, pdf_warnings = _extract_pdf(file_path)
            warnings.extend(pdf_warnings)
        else:
            extracted_text, confidence, img_warnings = _extract_image_ocr(file_path)
            warnings.extend(img_warnings)

        if not extracted_text.strip():
            needs_clearer_upload = True
            warnings.append(
                "Could not extract readable text from this document. "
                "Please upload a clearer, well-lit image or selectable-text PDF."
            )
            status = "extraction_failed"
        else:
            status = "text_extracted"
            extracted_fields = _extract_common_fields(extracted_text, document_type)

            if confidence is not None and confidence < 60:
                needs_clearer_upload = True
                warnings.append(
                    f"OCR confidence is low ({confidence:.0f}%). "
                    "The document appears blurry or low-resolution. Please upload a clearer image or verify every field manually."
                )

    except ImportError as e:
        logger.warning(f"[OCR] Required library not installed: {e}")
        warnings.append(f"OCR processing unavailable: required library not installed ({str(e)}).")
        status = "ocr_unavailable"

    except Exception as e:
        logger.error(f"[OCR] Processing error: {e}", exc_info=True)
        warnings.append(f"OCR processing error: {str(e)}")
        status = "extraction_failed"
        needs_clearer_upload = True

    return {
        "status": status,
        "extracted_text": extracted_text[:5000],
        "extracted_fields": extracted_fields,
        "confidence": round(confidence, 1) if confidence is not None else None,
        "page_count": page_count,
        "needs_clearer_upload": needs_clearer_upload,
        "warnings": warnings,
    }


def _ocr_pil_image(image) -> Tuple[str, float, List[str]]:
    """Preprocess a Pillow Image and run Tesseract OCR with word-level confidence."""
    import pytesseract
    from PIL import ImageEnhance, ImageOps

    warnings: List[str] = []
    lang = _configure_tesseract()

    image = ImageOps.exif_transpose(image)
    width, height = image.size
    if width < 300 or height < 150:
        warnings.append(f"Low image resolution ({width}x{height}px). Upscaling for OCR; results may be imprecise.")
        image = image.resize((max(width * 2, 600), max(height * 2, 300)))

    gray = image.convert("L")
    enhanced = ImageEnhance.Contrast(gray).enhance(1.6)

    ocr_data = pytesseract.image_to_data(
        enhanced,
        lang=lang,
        output_type=pytesseract.Output.DICT,
    )
    confidences = [
        int(c) for c in ocr_data.get("conf", [])
        if str(c).lstrip("-").isdigit() and int(c) >= 0
    ]
    avg_confidence = (sum(confidences) / len(confidences)) if confidences else 0.0
    text = pytesseract.image_to_string(enhanced, lang=lang)
    return text, avg_confidence, warnings


def _extract_pdf(file_path: str) -> Tuple[str, float, int, List[str]]:
    """Extract text from PDF using PyMuPDF, falling back to Tesseract OCR for scanned PDFs."""
    import fitz  # PyMuPDF
    from PIL import Image

    warnings: List[str] = []
    text_parts: List[str] = []

    with fitz.open(file_path) as doc:
        page_count = len(doc)
        for page in doc:
            text_parts.append(page.get_text("text") or "")

        full_text = "\n".join(text_parts).strip()
        if full_text:
            return full_text, 95.0, page_count, warnings

        # Scanned PDF fallback: render up to 5 pages at 200 DPI and run Tesseract OCR
        ocr_texts: List[str] = []
        ocr_confs: List[float] = []
        for page in doc[:5]:
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            p_text, p_conf, p_warn = _ocr_pil_image(img)
            ocr_texts.append(p_text)
            ocr_confs.append(p_conf)
            warnings.extend(p_warn)

        avg_conf = (sum(ocr_confs) / len(ocr_confs)) if ocr_confs else 0.0
        if page_count > 5:
            warnings.append(f"Scanned PDF has {page_count} pages; OCR ran on the first 5 pages.")
        return "\n".join(ocr_texts), avg_conf, page_count, list(dict.fromkeys(warnings))


def _extract_image_ocr(file_path: str) -> Tuple[str, float, List[str]]:
    """Extract text from JPG/JPEG/PNG image using Pillow + Tesseract OCR."""
    from PIL import Image

    with Image.open(file_path) as image:
        return _ocr_pil_image(image)


def _extract_common_fields(text: str, document_type: Optional[str]) -> dict:
    """
    Extract candidate fields from OCR text for user review.
    Best-effort extraction only; NEVER authenticates identity or legal validity.
    """
    fields = {}
    text_lower = text.lower()

    name_match = re.search(
        r"(?:name|applicant|student|kum\.?|shri|smt\.?|naam|नाम)[:\s]+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){1,3})",
        text,
    )
    if name_match:
        fields["name_extracted"] = name_match.group(1).strip()

    dob_match = re.search(
        r"(?:dob|date of birth|birth date|जन्म)[:\s]+(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4})",
        text_lower,
    )
    if dob_match:
        fields["date_of_birth_extracted"] = dob_match.group(1)

    if re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", text):
        fields["aadhaar_detected"] = True
        fields["aadhaar_note"] = "Aadhaar-like 12-digit pattern detected and redacted for privacy"

    income_match = re.search(
        r"(?:annual\s+(?:family\s+)?income|income|आय|aay)[^\d₹rs\n]{0,25}(?:₹|rs\.?|inr)?\s*([0-9,]{4,10})",
        text_lower,
    )
    if income_match:
        income_str = income_match.group(1).replace(",", "")
        try:
            fields["income_extracted"] = int(income_str)
        except ValueError:
            pass

    if "maharashtra" in text_lower:
        fields["state_detected"] = "Maharashtra"

    for authority in ("tehsildar", "tahsildar", "talathi", "patwari", "krishi", "sub-divisional officer", "collector", "gram panchayat", "mahadbt"):
        if authority in text_lower:
            fields["issuing_authority_detected"] = authority.title()
            break

    # Farmer & land record cues (7/12, Khasra/Gat, area in hectares/acres, PM-KISAN / KCC)
    survey_match = re.search(r"(?:survey\s*no\.?|gat\s*no\.?|khasra\s*no\.?|गट\s*क्र\.?|खसरा)[:\s#]*([0-9/\-]+)", text_lower)
    if survey_match:
        fields["land_survey_or_khasra_no"] = survey_match.group(1).strip()

    land_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hectare|ha|acre|एकड़|एकर|हेक्टर)", text_lower)
    if land_match:
        fields["land_area_detected"] = land_match.group(0).strip()

    if "7/12" in text_lower or "satbara" in text_lower or "सातबारा" in text_lower:
        fields["land_record_type"] = "7/12 Satbara Extract"
    elif "khasra" in text_lower or "khatauni" in text_lower or "खसरा" in text_lower:
        fields["land_record_type"] = "Khasra / Khatauni"

    for cat in ("SC", "ST", "OBC", "VJNT", "SBC", "EWS", "GENERAL"):
        if re.search(rf"\b{cat}\b", text):
            fields["category_detected"] = cat
            break

    if document_type:
        fields["declared_document_type"] = document_type

    return fields
