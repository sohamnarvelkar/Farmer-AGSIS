"""
AGSIS - RAG Retriever & Evidence-Backed Generation
Metadata-filtered semantic search in ChromaDB + source freshness/verification + grounded generation.
"""
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.llm import invoke_structured_llm
from app.agents.verification import _is_official_source, _check_source_freshness

logger = logging.getLogger("agsis.rag.retriever")


class EvidenceAnswerLLMOutput(BaseModel):
    answer: str
    cited_scheme_ids: List[str] = Field(default_factory=list)
    uncertainty_notes: List[str] = Field(default_factory=list)


def _build_where_filter(
    state: Optional[str] = None,
    category: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    section: Optional[str] = None,
) -> Optional[dict]:
    clauses = []
    if state:
        clauses.append({
            "$or": [
                {"applicable_state": {"$eq": state}},
                {"applicable_state": {"$eq": "all"}},
                {"jurisdiction": {"$eq": "central"}},
            ]
        })
    if category:
        clauses.append({"category": {"$eq": category}})
    if jurisdiction:
        clauses.append({"jurisdiction": {"$eq": jurisdiction}})
    if section:
        clauses.append({"section": {"$eq": section}})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def retrieve_scheme_evidence(
    query: str,
    state: Optional[str] = None,
    category: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    section: Optional[str] = None,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    Perform metadata-filtered semantic retrieval against ChromaDB.
    Attaches source verification and freshness metadata to every chunk.
    """
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        client = chromadb.PersistentClient(
            path=settings.chroma_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        collection = client.get_collection(settings.CHROMA_COLLECTION_NAME)
        count = collection.count()
        if count == 0:
            return []

        where_filter = _build_where_filter(state=state, category=category, jurisdiction=jurisdiction, section=section)
        kwargs: Dict[str, Any] = {
            "query_texts": [query],
            "n_results": min(top_k, count),
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            kwargs["where"] = where_filter

        raw = collection.query(**kwargs)
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        evidence_list: List[Dict[str, Any]] = []
        for doc, meta, dist in zip(docs, metas, distances):
            source_url = meta.get("source_url", "")
            last_verified = meta.get("last_verified", "")
            is_fresh, freshness_warning = _check_source_freshness(last_verified or None)
            is_official = _is_official_source(source_url)
            relevance = round(max(0.0, 1.0 - (dist / 2.0)), 3)

            evidence_list.append({
                "scheme_id": meta.get("scheme_id", ""),
                "scheme_name": meta.get("scheme_name", ""),
                "category": meta.get("category", "other"),
                "jurisdiction": meta.get("jurisdiction", "central"),
                "applicable_state": meta.get("applicable_state", "all"),
                "section": meta.get("section", "overview"),
                "relevance_score": relevance,
                "excerpt": doc,
                "source_url": source_url,
                "source_title": meta.get("source_title", ""),
                "is_official_source": is_official,
                "last_verified": last_verified,
                "is_fresh": is_fresh,
                "freshness_warning": freshness_warning,
                "verification_status": meta.get("verification_status", "PENDING"),
            })

        return evidence_list

    except Exception as e:
        logger.error(f"[RAG Retriever] Retrieval failed: {e}")
        return []


def generate_evidence_backed_answer(
    query: str,
    retrieved_chunks: List[Dict[str, Any]],
    language: str = "en",
) -> Dict[str, Any]:
    """
    Generate an answer strictly grounded in retrieved ChromaDB chunks.
    Never fabricates schemes, deadlines, amounts, or portal URLs.
    """
    if not retrieved_chunks:
        return {
            "answer": (
                "No reliable scheme records matching your query were found in the verified knowledge base. "
                "Please check official government portals (such as mahadbt.maharashtra.gov.in or myscheme.gov.in)."
            ),
            "citations": [],
            "warnings": ["Insufficient retrieved evidence to answer this query."],
            "grounded": False,
        }

    warnings: List[str] = []
    for chunk in retrieved_chunks:
        if not chunk.get("is_official_source"):
            warnings.append(f"Source for '{chunk['scheme_name']}' could not be confirmed as an official domain.")
        if not chunk.get("is_fresh") and chunk.get("freshness_warning"):
            warnings.append(f"'{chunk['scheme_name']}': {chunk['freshness_warning']}")

    # Deduplicate warnings
    warnings = list(dict.fromkeys(warnings))

    citations = []
    seen_ids = set()
    for c in retrieved_chunks:
        sid = c["scheme_id"]
        if sid not in seen_ids:
            seen_ids.add(sid)
            citations.append({
                "scheme_id": sid,
                "scheme_name": c["scheme_name"],
                "source_url": c["source_url"],
                "source_title": c["source_title"],
                "is_official_source": c["is_official_source"],
                "last_verified": c["last_verified"],
                "is_fresh": c["is_fresh"],
            })

    # Try LLM synthesis grounded strictly in chunks
    evidence_context = "\n\n".join(
        f"[{c['scheme_id']} | {c['scheme_name']} | section={c['section']} | source={c['source_url']}]\n{c['excerpt']}"
        for c in retrieved_chunks
    )
    llm_out = invoke_structured_llm(
        schema=EvidenceAnswerLLMOutput,
        system_prompt=(
            "You are the AGSIS RAG Evidence Assistant. Answer the user's question using ONLY "
            "the provided official scheme excerpts. NEVER invent benefit amounts, deadlines, "
            "eligibility rules, or portal URLs not present in the excerpts. "
            f"Respond in language '{language}'."
        ),
        user_prompt=f"Question: {query}\n\nRetrieved Evidence:\n{evidence_context}",
    )

    if llm_out and llm_out.answer:
        answer = llm_out.answer
        warnings.extend(llm_out.uncertainty_notes)
    else:
        # Deterministic evidence-backed fallback
        top_lines = [
            f"• {c['scheme_name']} ({c['section']}): {c['excerpt'][:240].strip()} [Source: {c['source_url']}]"
            for c in retrieved_chunks[:3]
        ]
        answer = (
            "Based on verified records in the AGSIS knowledge base:\n\n"
            + "\n".join(top_lines)
            + "\n\nNote: Always verify final eligibility and deadlines on the official portal."
        )

    return {
        "answer": answer,
        "citations": citations,
        "warnings": list(dict.fromkeys(warnings)),
        "grounded": True,
    }
