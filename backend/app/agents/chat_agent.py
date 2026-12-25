"""
AGSIS - Autonomous Agentic Chat Pipeline
Autonomously combines RAG retrieval, DB/seed scheme matching, deterministic
eligibility assessment, document checklists, and source verification to answer
citizen queries accurately with official citations.
"""
import logging
import re
from typing import Any, Dict, List, Optional

from app.agents.eligibility_assessment import assess_scheme_eligibility
from app.agents.verification import _is_official_source
from app.core.config import settings
from app.core.i18n import norm_lang
from app.rag.retriever import retrieve_scheme_evidence

logger = logging.getLogger("agsis.agents.chat_agent")


def _extract_profile_cues(message: str, base_profile: Optional[dict]) -> dict:
    """Merge saved farmer profile with any agricultural/demographic cues mentioned in chat."""
    profile = dict(base_profile or {})
    if "state" not in profile or not profile.get("state"):
        profile["state"] = "maharashtra"

    text = message.lower()
    # Age cue
    age_match = re.search(r"\b(\d{1,2})\s*(?:years?\s*old|yrs?|साल|वर्ष)\b", text)
    if age_match and not profile.get("age"):
        age_val = int(age_match.group(1))
        if 1 <= age_val <= 110:
            profile["age"] = age_val

    # Farmer occupation cues (default to farmer)
    if not profile.get("occupation"):
        if any(k in text for k in ("tenant", "leased", "lease", "bataidar", "किराए", "बटाईदार", "खंडाने")):
            profile["occupation"] = "tenant_farmer"
        elif any(k in text for k in ("dairy", "cow", "buffalo", "livestock", "दुग्ध", "पशुपालन")):
            profile["occupation"] = "dairy_livestock_farmer"
        elif any(k in text for k in ("fish", "fisheries", "मत्स्य")):
            profile["occupation"] = "fisheries_farmer"
        elif any(k in text for k in ("horticulture", "fruit", "orchard", "बागवानी", "फळबाग")):
            profile["occupation"] = "horticulture_farmer"
        else:
            profile["occupation"] = "farmer"

    # Land holding cues (acres / hectares / bigha)
    if not profile.get("land_holding_acres"):
        acre_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:acres?|एकर|एकड़)", text)
        hect_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hectares?|ha|हेक्टेयर|हेक्टर)", text)
        if acre_match:
            profile["land_holding_acres"] = float(acre_match.group(1))
        elif hect_match:
            profile["land_holding_acres"] = round(float(hect_match.group(1)) * 2.471, 2)

    # Gender cues
    if not profile.get("gender"):
        if any(k in text for k in ("woman", "women", "female", "महिला", "स्त्री")):
            profile["gender"] = "female"
        elif any(k in text for k in ("male", "man", "पुरुष")):
            profile["gender"] = "male"

    # Category cues
    if not profile.get("caste_category"):
        for cat in ("sc", "st", "obc", "ews", "vjnt", "sbc"):
            if re.search(rf"\b{cat}\b", text):
                profile["caste_category"] = cat.upper()
                break

    # Income cues (e.g. "1.5 lakh", "200000")
    if not profile.get("annual_income"):
        lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac|लाख)", text)
        if lakh_match:
            profile["annual_income"] = float(lakh_match.group(1)) * 100000

    return profile


def _match_schemes(query: str, schemes: List[dict], rag_chunks: List[dict], limit: int = 3) -> List[dict]:
    """Rank and match schemes using RAG scheme_ids + keyword/fuzzy matching."""
    q_lower = query.lower()
    tokens = [t for t in re.findall(r"[a-z0-9\u0900-\u097f]+", q_lower) if len(t) >= 2]
    rag_ids = {c.get("scheme_id"): c.get("relevance_score", 0.5) for c in rag_chunks if c.get("scheme_id")}

    scored: List[tuple] = []
    for s in schemes:
        score = 0.0
        sid = s.get("id", "")
        if sid in rag_ids:
            score += 5.0 + float(rag_ids[sid]) * 3.0

        haystack = " ".join([
            str(s.get("scheme_name", "")),
            str(s.get("scheme_name_hi", "") or ""),
            str(s.get("scheme_name_mr", "") or ""),
            str(s.get("category", "")),
            str(s.get("department", "") or ""),
            str(s.get("description", "") or ""),
            str(s.get("benefits", "") or ""),
            str(s.get("eligibility_summary", "") or ""),
        ]).lower()

        for tok in tokens:
            if tok in haystack:
                score += 1.5
            if tok in str(s.get("scheme_name", "")).lower():
                score += 2.5

        # Common agricultural acronym & topic boosts
        if ("kisan" in q_lower or "shetkari" in q_lower or "किसान" in q_lower or "शेतकरी" in q_lower) and ("kisan" in haystack or "shetkari" in haystack):
            score += 5.0
        if ("pmfby" in q_lower or "insurance" in q_lower or "bima" in q_lower or "बीमा" in q_lower or "विमा" in q_lower) and ("fasal bima" in haystack or "crop_insurance" in haystack):
            score += 7.0
        if ("kcc" in q_lower or "credit" in q_lower or "loan" in q_lower or "कर्ज" in q_lower) and ("kisan credit card" in haystack or "credit_subsidy" in haystack):
            score += 7.0
        if ("solar" in q_lower or "kusum" in q_lower or "pump" in q_lower or "सोलर" in q_lower or "सौर" in q_lower) and ("kusum" in haystack or "solar" in haystack):
            score += 7.0
        if ("drip" in q_lower or "sprinkler" in q_lower or "irrigation" in q_lower or "सिंचाई" in q_lower or "ठिबक" in q_lower or "pocra" in q_lower) and ("irrigation" in haystack or "drip" in haystack or "pocra" in haystack):
            score += 6.0
        if ("tractor" in q_lower or "machinery" in q_lower or "smam" in q_lower or "ट्रैक्टर" in q_lower or "ट्रॅक्टर" in q_lower) and ("mechanization" in haystack or "tractor" in haystack):
            score += 7.0
        if ("soil" in q_lower or "organic" in q_lower or "pkvy" in q_lower or "मृदा" in q_lower or "जैविक" in q_lower or "सेंद्रिय" in q_lower) and ("soil" in haystack or "organic" in haystack):
            score += 6.0
        if ("pension" in q_lower or "maandhan" in q_lower or "पेंशन" in q_lower or "पेन्शन" in q_lower) and ("maandhan" in haystack or "pension" in haystack):
            score += 7.0

        if score > 0:
            scored.append((score, s))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored[:limit]]


def _build_structured_fallback(
    lang: str,
    matched_schemes: List[dict],
    assessments: List[dict],
    rag_chunks: List[dict],
) -> str:
    """Build a detailed, grounded, multilingual response from real scheme & eligibility data."""
    if not matched_schemes and not rag_chunks:
        return {
            "hi": (
                "मैं आपको महाराष्ट्र और केंद्र सरकार की योजनाओं, पात्रता, आवश्यक दस्तावेजों और आवेदन प्रक्रिया "
                "के बारे में सटीक जानकारी दे सकता हूँ। कृपया योजना का नाम (जैसे MahaDBT, नमो शेतकरी, "
                "लाडकी बहीण, MJPJAY) या अपनी आवश्यकता बताएं।"
            ),
            "mr": (
                "मी तुम्हाला महाराष्ट्र आणि केंद्र सरकारच्या योजना, पात्रता, आवश्यक कागदपत्रे आणि अर्ज प्रक्रियेबद्दल "
                "अचूक माहिती देऊ शकतो. कृपया योजनेचे नाव (उदा. MahaDBT, नमो शेतकरी, लाडकी बहीण, MJPJAY) "
                "किंवा तुमची गरज सांगा."
            ),
        }.get(
            lang,
            "I can explain verified Maharashtra and Central schemes, check your indicative eligibility, "
            "list required documents, and share official portal links. Ask me about a specific scheme "
            "(e.g. MahaDBT EBC, Namo Shetkari, Ladki Bahin, MJPJAY) or your category (student, farmer, health).",
        )

    lines: List[str] = []
    header = {
        "hi": "यहाँ आपके प्रश्न से संबंधित सत्यापित सरकारी योजनाओं की जानकारी है:\n",
        "mr": "तुमच्या प्रश्नाशी संबंधित प्रमाणित सरकारी योजनांची माहिती खालीलप्रमाणे आहे:\n",
    }.get(lang, "Here is verified information for the matching government schemes:\n")
    lines.append(header)

    assess_by_id = {a["scheme_id"]: a for a in assessments}
    for s in matched_schemes:
        sid = s.get("id", "")
        name = s.get("scheme_name", sid)
        benefits = s.get("benefits") or s.get("description") or ""
        elig_summary = s.get("eligibility_summary") or ""
        portal = s.get("official_portal_url") or s.get("official_source_url") or ""
        docs = [
            str(d.get("document_name") or d.get("name") or d) if isinstance(d, dict) else str(d)
            for d in (s.get("required_documents") or [])[:5]
        ]

        lines.append(f"• {name}")
        if benefits:
            lbl = {"hi": "लाभ", "mr": "लाभ"}.get(lang, "Benefits")
            lines.append(f"  - {lbl}: {benefits[:240]}")
        if elig_summary:
            lbl = {"hi": "पात्रता", "mr": "पात्रता"}.get(lang, "Eligibility")
            lines.append(f"  - {lbl}: {elig_summary[:240]}")

        elig = assess_by_id.get(sid)
        if elig:
            status_lbl = {"hi": "आपकी अनुमानित स्थिति", "mr": "तुमची अंदाजे स्थिती"}.get(lang, "Your Indicative Status")
            lines.append(f"  - {status_lbl}: {elig['overall_status']}")
            if elig.get("conditions"):
                first_exp = elig["conditions"][0].get("explanation", "")
                if first_exp:
                    lines.append(f"    ({first_exp})")

        if docs:
            lbl = {"hi": "आवश्यक दस्तावेज़", "mr": "आवश्यक कागदपत्रे"}.get(lang, "Key Documents")
            lines.append(f"  - {lbl}: {', '.join(docs)}")
        if portal:
            lbl = {"hi": "आधिकारिक पोर्टल", "mr": "अधिकृत पोर्टल"}.get(lang, "Official Portal")
            lines.append(f"  - {lbl}: {portal}")
        lines.append("")

    footer = {
        "hi": "नोट: यह जानकारी केवल मार्गदर्शन के लिए है। आवेदन करने से पहले आधिकारिक पोर्टल पर पुष्टि अवश्य करें।",
        "mr": "टीप: ही माहिती केवळ मार्गदर्शनासाठी आहे. अर्ज करण्यापूर्वी अधिकृत पोर्टलवर खात्री करा.",
    }.get(lang, "Note: Always verify final eligibility and deadlines on the official government portal.")
    lines.append(footer)
    return "\n".join(lines).strip()


async def run_autonomous_chat_agent(
    message: str,
    language: str,
    conversation_history: List[dict],
    schemes: List[dict],
    saved_profile: Optional[dict] = None,
) -> Dict[str, Any]:
    """
    Autonomous agentic pipeline for chat queries:
    1. Extract profile cues + merge with saved profile
    2. Retrieve RAG evidence from ChromaDB + match DB/seed schemes
    3. Run deterministic eligibility + document + verification checks
    4. Synthesize grounded explanation via LLM (or structured multilingual fallback)
    """
    lang = norm_lang(language)
    effective_profile = _extract_profile_cues(message, saved_profile)

    # 1. Semantic RAG retrieval
    rag_chunks = retrieve_scheme_evidence(query=message, top_k=5)

    # 2. Match top schemes from DB / seed
    matched_schemes = _match_schemes(message, schemes, rag_chunks, limit=3)

    # 3. Autonomously evaluate eligibility & verify official sources
    assessments: List[dict] = []
    sources: List[dict] = []
    seen_urls = set()
    suggested_schemes: List[dict] = []

    for s in matched_schemes:
        elig = assess_scheme_eligibility(s, effective_profile, language=lang)
        assessments.append(elig)

        portal_url = s.get("official_portal_url") or s.get("official_source_url") or ""
        if portal_url and portal_url not in seen_urls:
            seen_urls.add(portal_url)
            sources.append({
                "title": s.get("scheme_name", "Official Portal"),
                "url": portal_url,
                "is_official": _is_official_source(portal_url),
            })

        suggested_schemes.append({
            "id": s.get("id"),
            "scheme_name": s.get("scheme_name"),
            "category": s.get("category"),
            "official_portal_url": portal_url,
            "eligibility_status": elig["overall_status"],
        })

    for c in rag_chunks:
        u = c.get("source_url") or ""
        if u and u not in seen_urls:
            seen_urls.add(u)
            sources.append({
                "title": c.get("source_title") or c.get("scheme_id") or "Official Reference",
                "url": u,
                "is_official": bool(c.get("is_official_source", _is_official_source(u))),
            })

    # 4. Synthesize grounded response via LLM if configured
    response_text: Optional[str] = None
    if settings.llm_available:
        try:
            if settings.LLM_PROVIDER == "google":
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm = ChatGoogleGenerativeAI(
                    model=settings.LLM_MODEL,
                    google_api_key=settings.LLM_API_KEY,
                    temperature=0.2,
                )
            elif settings.LLM_PROVIDER == "openai":
                from langchain_openai import ChatOpenAI
                llm = ChatOpenAI(
                    model=settings.LLM_MODEL,
                    api_key=settings.LLM_API_KEY,
                    temperature=0.2,
                )
            elif settings.LLM_PROVIDER == "anthropic":
                from langchain_anthropic import ChatAnthropic
                llm = ChatAnthropic(
                    model=settings.LLM_MODEL,
                    api_key=settings.LLM_API_KEY,
                    temperature=0.2,
                )
            else:
                llm = None

            if llm is not None:
                from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

                lang_instruction = {
                    "hi": "Respond strictly in Hindi (Devanagari script). Keep explanations clear and citizen-friendly.",
                    "mr": "Respond strictly in Marathi (Devanagari script). Keep explanations clear and citizen-friendly.",
                }.get(lang, "Respond in clear, plain English.")

                scheme_facts = []
                for s, elig in zip(matched_schemes, assessments):
                    scheme_facts.append({
                        "scheme_id": s.get("id"),
                        "scheme_name": s.get("scheme_name"),
                        "department": s.get("department"),
                        "benefits": s.get("benefits"),
                        "eligibility_summary": s.get("eligibility_summary"),
                        "required_documents": [
                            str(d.get("document_name") or d.get("name") or d) if isinstance(d, dict) else str(d)
                            for d in (s.get("required_documents") or [])
                        ],
                        "application_procedure": s.get("application_procedure"),
                        "official_portal_url": s.get("official_portal_url"),
                        "deterministic_eligibility": {
                            "overall_status": elig["overall_status"],
                            "conditions": [
                                {"condition": c["condition"], "state": c["state"], "explanation": c["explanation"]}
                                for c in elig.get("conditions", [])
                            ],
                        },
                    })

                rag_excerpts = [
                    {
                        "scheme_id": c.get("scheme_id"),
                        "source_url": c.get("source_url"),
                        "excerpt": c.get("excerpt"),
                    }
                    for c in rag_chunks[:4]
                ]

                system_prompt = f"""You are KrishiSaarthi (Farmer AGSIS) Autonomous Agricultural Scheme Assistant — a multi-agent AI guide helping Indian farmers discover agricultural subsidies, crop insurance, credit, irrigation, and income support schemes.

{lang_instruction}

STRICT RULES:
1. Base your answer ONLY on the Verified Scheme Facts, Deterministic Eligibility Results, and RAG Evidence below.
2. NEVER fabricate scheme names, subsidy percentages, benefit amounts, deadlines, or eligibility criteria.
3. Explain agricultural schemes clearly in plain, farmer-friendly language: include benefits/subsidy rates, key eligibility rules (including landholding & ownership), the farmer's indicative eligibility status, required documents (such as 7/12 extract, Khasra-Khatauni, Aadhaar, Bank Passbook), and the official government portal URL.
4. NEVER guarantee approval or claim you can submit applications.
5. Remind the farmer to verify final details on the official government portal or at their nearest Krishi Vigyan Kendra (KVK) / CSC / Taluka Agriculture Office.

Farmer Profile Context: {effective_profile}
Verified Scheme Facts & Eligibility: {scheme_facts}
RAG Evidence Excerpts: {rag_excerpts}
"""
                messages = [SystemMessage(content=system_prompt)]
                for m in conversation_history[-6:]:
                    if m["role"] == "user":
                        messages.append(HumanMessage(content=m["content"]))
                    else:
                        messages.append(AIMessage(content=m["content"]))
                messages.append(HumanMessage(content=message))

                llm_res = await llm.ainvoke(messages)
                content = llm_res.content
                if isinstance(content, list):
                    parts = [
                        str(b.get("text", "")) if isinstance(b, dict) and b.get("type") == "text"
                        else (b if isinstance(b, str) else "")
                        for b in content
                    ]
                    response_text = "\n".join(p for p in parts if p).strip()
                else:
                    response_text = str(content).strip()
        except Exception as exc:
            logger.warning(f"[ChatAgent] LLM synthesis failed, using grounded fallback: {exc}")

    if not response_text:
        response_text = _build_structured_fallback(lang, matched_schemes, assessments, rag_chunks)

    return {
        "response": response_text,
        "sources": sources,
        "suggested_schemes": suggested_schemes,
    }
