"""
AGSIS - RAG Ingestion Pipeline
Official-source ingestion, PDF/webpage extraction, text cleaning,
metadata extraction, LangChain chunking, and ChromaDB vector indexing.
"""
import logging
import json
import re
from html.parser import HTMLParser
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.services.scheme_seed import SEED_SCHEMES
from app.agents.verification import _is_official_source

logger = logging.getLogger("agsis.rag.ingestor")


class _HTMLTextExtractor(HTMLParser):
    """Lightweight HTML-to-text and link extractor skipping script/style/nav boilerplate."""

    def __init__(self, base_url: str = ""):
        super().__init__()
        self._base_url = base_url
        self._skip_depth = 0
        self._skip_tags = {"script", "style", "noscript", "svg", "nav", "footer"}
        self._chunks: List[str] = []
        self.title: str = ""
        self._in_title = False
        self._current_href: Optional[str] = None
        self._current_link_text: List[str] = []
        self.links: List[Dict[str, Any]] = []
        self._seen_urls = set()

    def handle_starttag(self, tag: str, attrs):
        t = tag.lower()
        if t in self._skip_tags:
            self._skip_depth += 1
        if t == "title":
            self._in_title = True
        if t == "a" and self._skip_depth == 0:
            attr_map = dict(attrs)
            href = (attr_map.get("href") or "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                from urllib.parse import urljoin
                abs_url = urljoin(self._base_url, href) if self._base_url else href
                if abs_url.startswith(("http://", "https://")):
                    self._current_href = abs_url
                    self._current_link_text = []

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if t in self._skip_tags and self._skip_depth > 0:
            self._skip_depth -= 1
        if t == "title":
            self._in_title = False
        if t == "a" and self._current_href:
            label = " ".join(self._current_link_text).strip()
            if self._current_href not in self._seen_urls:
                self._seen_urls.add(self._current_href)
                self.links.append({
                    "title": label or self._current_href,
                    "url": self._current_href,
                    "is_official": _is_official_source(self._current_href),
                    "is_pdf": self._current_href.lower().split("?")[0].endswith(".pdf"),
                })
            self._current_href = None
            self._current_link_text = []
        if t in {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "br"}:
            self._chunks.append("\n")

    def handle_data(self, data: str):
        if self._in_title and not self.title:
            self.title = data.strip()
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self._chunks.append(stripped + " ")
                if self._current_href:
                    self._current_link_text.append(stripped)

    def get_text(self) -> str:
        return "".join(self._chunks)


def clean_text(raw_text: str) -> str:
    """Clean extracted text by removing control characters and normalizing whitespace."""
    if not raw_text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", raw_text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> Dict[str, Any]:
    """Extract and clean text from an official scheme PDF using PyMuPDF."""
    import fitz  # PyMuPDF

    pages_text: List[str] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        page_count = len(doc)
        doc_metadata = doc.metadata or {}
        for page in doc:
            page_txt = page.get_text("text") or ""
            if page_txt.strip():
                pages_text.append(page_txt)

    cleaned = clean_text("\n\n".join(pages_text))
    return {
        "text": cleaned,
        "page_count": page_count,
        "title": doc_metadata.get("title") or "",
        "char_count": len(cleaned),
    }


async def extract_text_from_url(url: str, follow_links: bool = True) -> Dict[str, Any]:
    """
    Fetch an official webpage (or remote PDF) and extract cleaned text + links.
    If follow_links=True on an HTML page, also fetches the top linked official PDF/guideline.
    """
    import httpx

    is_official = _is_official_source(url)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/pdf,*/*;q=0.8",
    }
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, verify=True) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        final_url = str(response.url)
        content_type = response.headers.get("content-type", "").lower()

        if "application/pdf" in content_type or url.lower().endswith(".pdf"):
            pdf_res = extract_text_from_pdf_bytes(response.content)
            return {
                "url": final_url,
                "is_official_domain": is_official,
                "content_type": "pdf",
                "title": pdf_res["title"] or url,
                "text": pdf_res["text"],
                "char_count": pdf_res["char_count"],
                "extracted_links": [],
            }

        parser = _HTMLTextExtractor(base_url=final_url)
        parser.feed(response.text)
        cleaned = clean_text(parser.get_text())
        links = parser.links[:25]

        # Autonomously follow up to 1 linked official PDF or guideline sub-page
        if follow_links and links:
            candidate_links = [
                lk for lk in links
                if lk["is_official"] and (
                    lk["is_pdf"]
                    or any(w in lk["title"].lower() for w in ("guideline", "scheme", "eligibility", "apply", "notification"))
                )
            ]
            if candidate_links:
                sub_url = candidate_links[0]["url"]
                if sub_url != final_url:
                    try:
                        sub_res = await client.get(sub_url, headers={"User-Agent": "AGSIS-Bot/1.0"})
                        if sub_res.status_code == 200:
                            sub_ct = sub_res.headers.get("content-type", "").lower()
                            if "application/pdf" in sub_ct or sub_url.lower().endswith(".pdf"):
                                sub_txt = extract_text_from_pdf_bytes(sub_res.content)["text"]
                            else:
                                sub_parser = _HTMLTextExtractor(base_url=str(sub_res.url))
                                sub_parser.feed(sub_res.text)
                                sub_txt = clean_text(sub_parser.get_text())
                            if sub_txt:
                                cleaned = f"{cleaned}\n\n--- Linked Official Resource ({sub_url}) ---\n{sub_txt[:6000]}"
                    except Exception as exc:
                        logger.debug(f"Could not follow linked URL {sub_url}: {exc}")

        return {
            "url": final_url,
            "is_official_domain": is_official,
            "content_type": "html",
            "title": parser.title or url,
            "text": cleaned,
            "char_count": len(cleaned),
            "extracted_links": links,
        }


def extract_scheme_metadata(text: str, source_url: str = "") -> Dict[str, Any]:
    """
    Extract candidate metadata signals from cleaned official text.
    Never invents deadlines or benefit amounts if not explicitly present.
    """
    income_matches = re.findall(r"(?:₹|Rs\.?|INR)\s*([0-9,]+(?:\.[0-9]+)?)", text, flags=re.IGNORECASE)
    portal_urls = list(dict.fromkeys(re.findall(r"https?://[^\s\)\],\"']+\.(?:gov\.in|nic\.in)[^\s\)\],\"']*", text)))
    return {
        "source_url": source_url,
        "is_official_domain": _is_official_source(source_url) if source_url else False,
        "detected_amounts_raw": income_matches[:5],
        "detected_official_urls": portal_urls[:5],
        "word_count": len(text.split()),
    }


def autonomously_extract_scheme_info(text: str, source_url: str = "", title: str = "") -> Dict[str, Any]:
    """
    Autonomously extract structured scheme information (name, benefits,
    eligibility summary, required documents, category, and official URLs)
    from cleaned text fetched from an external website or remote PDF.
    """
    meta = extract_scheme_metadata(text, source_url)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 20]

    benefit_kw = ("benefit", "assistance", "scholarship", "waiver", "subsidy", "pension", "grant", "cover", "₹", "rs.", "inr", "per month", "per year")
    elig_kw = ("eligible", "eligibility", "applicant", "income", "resident", "domicile", "age", "student", "farmer", "woman", "women", "family")
    benefit_sents = [s for s in sentences if any(k in s.lower() for k in benefit_kw)][:4]
    elig_sents = [s for s in sentences if any(k in s.lower() for k in elig_kw)][:4]

    doc_catalog = [
        ("Aadhaar Card", ("aadhaar", "aadhar")),
        ("Income Certificate", ("income certificate", "income proof", "annual income")),
        ("Domicile Certificate", ("domicile", "residence proof", "resident of maharashtra")),
        ("Caste / Category Certificate", ("caste certificate", "sc/st", "obc", "non-creamy")),
        ("Bank Passbook / Account Details", ("bank account", "bank passbook", "ifsc")),
        ("Ration Card", ("ration card",)),
        ("Educational Marksheet / Bonafide Certificate", ("marksheet", "bonafide", "admission letter")),
        ("Land Record (7/12 Extract / Satbara)", ("7/12", "satbara", "land record", "khata")),
    ]
    text_lower = text.lower()
    detected_docs = [
        {"document_name": doc_name, "is_mandatory": True}
        for doc_name, keywords in doc_catalog
        if any(k in text_lower for k in keywords)
    ]

    # Infer category from fetched content
    category = "financial_assistance"
    if any(k in text_lower for k in ("scholarship", "student", "tuition", "hostel", "university")):
        category = "education"
    elif any(k in text_lower for k in ("farmer", "agriculture", "crop", "shetkari", "kisan")):
        category = "agriculture"
    elif any(k in text_lower for k in ("health", "hospital", "medical", "arogya", "insurance")):
        category = "healthcare"
    elif any(k in text_lower for k in ("woman", "women", "mahila", "ladki", "girl")):
        category = "women_empowerment"
    elif any(k in text_lower for k in ("housing", "awas", "home")):
        category = "housing"

    jurisdiction = "state" if "maharashtra" in text_lower else "central"
    applicable_state = "maharashtra" if "maharashtra" in text_lower else "all"

    clean_title = clean_text(title or "")
    if not clean_title or clean_title.startswith("http"):
        clean_title = sentences[0][:120] if sentences else "Extracted Government Scheme"

    return {
        "scheme_name": clean_title[:250],
        "category": category,
        "jurisdiction": jurisdiction,
        "applicable_state": applicable_state,
        "description": " ".join(sentences[:3])[:600],
        "benefits": " ".join(benefit_sents)[:500] if benefit_sents else "",
        "eligibility_summary": " ".join(elig_sents)[:500] if elig_sents else "",
        "required_documents": detected_docs,
        "official_portal_url": meta["detected_official_urls"][0] if meta["detected_official_urls"] else source_url,
        **meta,
    }


def _get_chroma_client():
    """Get ChromaDB persistent client."""
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    return chromadb.PersistentClient(
        path=settings.chroma_path,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def _get_or_create_collection(client, reset: bool = False):
    """Get or create the scheme collection."""
    if reset:
        try:
            client.delete_collection(settings.CHROMA_COLLECTION_NAME)
            logger.info(f"Deleted existing collection '{settings.CHROMA_COLLECTION_NAME}'")
        except Exception:
            pass

    return client.get_or_create_collection(
        name=settings.CHROMA_COLLECTION_NAME,
        metadata={"description": "AGSIS Government Scheme Knowledge Base"},
    )


def _prepare_scheme_documents(scheme: dict) -> List[dict]:
    """
    Convert a scheme record into section-specific searchable chunks with rich metadata.
    Uses LangChain RecursiveCharacterTextSplitter for long text sections.
    """
    chunks = []
    scheme_id = scheme["id"]
    last_verified = scheme.get("last_verified_date")
    last_verified_str = last_verified.isoformat() if isinstance(last_verified, datetime) else str(last_verified or "")

    base_metadata = {
        "scheme_id": scheme_id,
        "scheme_name": scheme["scheme_name"],
        "category": scheme.get("category", "other"),
        "jurisdiction": scheme.get("jurisdiction", "central"),
        "applicable_state": scheme.get("applicable_state") or "all",
        "department": scheme.get("department") or "",
        "source_url": scheme.get("official_source_url") or scheme.get("official_portal_url") or "",
        "source_title": scheme.get("source_title") or scheme["scheme_name"],
        "verification_status": scheme.get("verification_status", "PENDING"),
        "last_verified": last_verified_str,
    }

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    sections = []

    overview_text = clean_text(
        f"Scheme: {scheme['scheme_name']}\n"
        f"Department: {scheme.get('department', 'N/A')}\n"
        f"Category: {scheme.get('category', 'other')}\n"
        f"Jurisdiction: {scheme.get('jurisdiction', 'central')}\n"
        f"State: {scheme.get('applicable_state', 'all')}\n"
        f"Target Beneficiaries: {', '.join(scheme.get('target_beneficiaries') or [])}\n"
        f"Description: {scheme.get('description', 'N/A')}"
    )
    sections.append(("overview", overview_text))

    if scheme.get("eligibility_summary") or scheme.get("eligibility_rules"):
        eligibility_text = clean_text(
            f"Scheme: {scheme['scheme_name']}\n"
            f"Eligibility Criteria: {scheme.get('eligibility_summary', '')}\n"
            f"Structured Rules: {json.dumps(scheme.get('eligibility_rules') or {}, default=str)}"
        )
        sections.append(("eligibility", eligibility_text))

    if scheme.get("benefits"):
        amt = f"\nAmount: ₹{scheme['benefit_amount']:,.0f}" if scheme.get("benefit_amount") else ""
        benefits_text = clean_text(
            f"Scheme: {scheme['scheme_name']}\n"
            f"Benefits: {scheme['benefits']}{amt}"
        )
        sections.append(("benefits", benefits_text))

    docs = scheme.get("required_documents") or []
    if docs:
        doc_names = [d["name"] if isinstance(d, dict) else str(d) for d in docs]
        docs_text = clean_text(
            f"Scheme: {scheme['scheme_name']}\n"
            f"Required Documents: {', '.join(doc_names)}"
        )
        sections.append(("documents", docs_text))

    if scheme.get("application_procedure"):
        proc_text = clean_text(
            f"Scheme: {scheme['scheme_name']}\n"
            f"Official Portal: {scheme.get('official_portal_url', 'Not specified')}\n"
            f"Application Procedure:\n{scheme['application_procedure']}"
        )
        sections.append(("application", proc_text))

    for section_name, section_text in sections:
        split_texts = splitter.split_text(section_text)
        for idx, chunk_text in enumerate(split_texts):
            chunk_id = f"{scheme_id}_{section_name}_{idx}"
            chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "metadata": {**base_metadata, "section": section_name},
            })

    return chunks


async def ingest_official_document(
    scheme: dict,
    extracted_text: str,
    source_url: str,
    source_title: str,
    section_name: str = "official_document",
) -> dict:
    """Chunk and index an extracted official PDF or webpage into ChromaDB."""
    cleaned = clean_text(extracted_text)
    if not cleaned:
        return {"status": "empty", "chunks_indexed": 0}

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    parts = splitter.split_text(cleaned)

    now_iso = datetime.now(timezone.utc).isoformat()
    client = _get_chroma_client()
    collection = _get_or_create_collection(client, reset=False)

    ids = [f"{scheme['id']}_{section_name}_{i}" for i in range(len(parts))]
    metadatas = [
        {
            "scheme_id": scheme["id"],
            "scheme_name": scheme["scheme_name"],
            "category": scheme.get("category", "other"),
            "jurisdiction": scheme.get("jurisdiction", "central"),
            "applicable_state": scheme.get("applicable_state") or "all",
            "department": scheme.get("department") or "",
            "source_url": source_url,
            "source_title": source_title or scheme["scheme_name"],
            "verification_status": "VERIFIED" if _is_official_source(source_url) else "UNVERIFIED",
            "last_verified": now_iso,
            "section": section_name,
        }
        for _ in parts
    ]
    collection.upsert(ids=ids, documents=parts, metadatas=metadatas)

    return {
        "status": "indexed",
        "scheme_id": scheme["id"],
        "chunks_indexed": len(parts),
        "is_official_domain": _is_official_source(source_url),
        "extracted_metadata": extract_scheme_metadata(cleaned, source_url),
    }


def delete_scheme_vectors(scheme_id: str) -> None:
    """Remove all vector chunks belonging to a scheme_id from ChromaDB."""
    try:
        client = _get_chroma_client()
        collection = client.get_collection(settings.CHROMA_COLLECTION_NAME)
        collection.delete(where={"scheme_id": scheme_id})
    except Exception as e:
        logger.warning(f"[RAG] Could not delete vectors for {scheme_id}: {e}")


async def ingest_schemes(
    schemes: Optional[List[dict]] = None,
    force_rebuild: bool = False,
) -> dict:
    """
    Ingest scheme records into ChromaDB.
    Returns status report.
    """
    if schemes is None:
        schemes = SEED_SCHEMES

    errors = []
    indexed = 0
    total_chunks = 0

    try:
        client = _get_chroma_client()
        collection = _get_or_create_collection(client, reset=force_rebuild)

        for scheme in schemes:
            try:
                chunks = _prepare_scheme_documents(scheme)
                if not chunks:
                    continue
                collection.upsert(
                    ids=[c["id"] for c in chunks],
                    documents=[c["text"] for c in chunks],
                    metadatas=[c["metadata"] for c in chunks],
                )
                indexed += 1
                total_chunks += len(chunks)
                logger.info(f"[RAG] Indexed scheme: {scheme['id']} ({len(chunks)} chunks)")
            except Exception as e:
                error_msg = f"Failed to index scheme {scheme.get('id', '?')}: {str(e)}"
                logger.error(f"[RAG] {error_msg}")
                errors.append(error_msg)

        return {
            "status": "completed" if not errors else "completed_with_errors",
            "total_schemes": len(schemes),
            "indexed_schemes": indexed,
            "total_chunks": total_chunks,
            "errors": errors,
        }

    except Exception as e:
        logger.error(f"[RAG] Fatal ingestion error: {e}", exc_info=True)
        return {
            "status": "failed",
            "total_schemes": len(schemes),
            "indexed_schemes": indexed,
            "total_chunks": total_chunks,
            "errors": [str(e)],
        }


def get_collection_status() -> dict:
    """Get current vector database status."""
    try:
        client = _get_chroma_client()
        collection = client.get_collection(settings.CHROMA_COLLECTION_NAME)
        return {
            "status": "available",
            "collection_name": settings.CHROMA_COLLECTION_NAME,
            "document_count": collection.count(),
            "persist_directory": settings.chroma_path,
        }
    except Exception as e:
        return {
            "status": "unavailable",
            "error": str(e),
        }
