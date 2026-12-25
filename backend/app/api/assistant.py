"""AGSIS - AI Chat Assistant Router"""
import logging
import uuid
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.session import get_db
from app.models.models import CitizenProfile
from app.schemas.schemas import ChatRequest, ChatResponse
from app.core.security import get_current_user_id
from app.core.config import settings
from app.core.i18n import msg, norm_lang
from app.agents.chat_agent import run_autonomous_chat_agent, detect_message_language
from app.services.scheme_service import get_all_schemes_from_db
from app.services.scheme_seed import SEED_SCHEMES

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])
logger = logging.getLogger("agsis.api.assistant")

# In-memory conversation store (use Redis in production)
_conversations: dict = {}

CHAT_DISCLAIMER = (
    "AGSIS AI Assistant provides guidance based on publicly available scheme information. "
    "This is not official government advice. Always verify with the official scheme portal."
)


async def _get_llm_response(
    message: str,
    conversation_history: List[dict],
    language: str,
    context: Optional[dict] = None,
) -> str:
    """Get response from configured LLM provider."""
    if not settings.llm_available:
        return _fallback_response(message, language)

    try:
        if settings.LLM_PROVIDER == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(
                model=settings.LLM_MODEL,
                google_api_key=settings.LLM_API_KEY,
                temperature=0.3,
            )
        elif settings.LLM_PROVIDER == "openai":
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=settings.LLM_MODEL,
                api_key=settings.LLM_API_KEY,
                temperature=0.3,
            )
        elif settings.LLM_PROVIDER == "anthropic":
            from langchain_anthropic import ChatAnthropic
            llm = ChatAnthropic(
                model=settings.LLM_MODEL,
                api_key=settings.LLM_API_KEY,
                temperature=0.3,
            )
        else:
            return _fallback_response(message, language)

        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

        lang_instruction = {
            "hi": "Respond in Hindi (Devanagari script). Keep responses clear and simple.",
            "mr": "Respond in Marathi (Devanagari script). Keep responses clear and simple.",
        }.get(language, "Respond in English. Keep responses clear and concise.")

        system_prompt = f"""You are AGSIS Assistant — an AI guide helping Indian citizens discover government welfare schemes.

{lang_instruction}

STRICT RULES:
1. Only discuss government welfare schemes, eligibility, documents and application procedures.
2. NEVER fabricate scheme names, benefit amounts, deadlines or eligibility conditions.
3. NEVER claim that you can submit applications or guarantee eligibility.
4. ALWAYS remind users to verify with official portals.
5. If you don't know something, say so clearly. Do not guess.
6. When asked about Aadhaar, bank accounts or sensitive information, explain why they may be needed but never ask for actual numbers.
7. The final eligibility decision rests with the government authority, not AGSIS.

Context: {context or 'No citizen profile context available.'}
"""

        messages = [SystemMessage(content=system_prompt)]
        for msg in conversation_history[-8:]:  # Last 8 messages for context
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))
        messages.append(HumanMessage(content=message))

        response = await llm.ainvoke(messages)
        content = response.content
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(str(block.get("text", "")))
                elif isinstance(block, str):
                    parts.append(block)
            return "\n".join(p for p in parts if p).strip() or _fallback_response(message, language)
        return str(content)

    except Exception as e:
        logger.error(f"[ChatAPI] LLM error: {e}")
        return _fallback_response(message, language)


def _fallback_response(message: str, language: str) -> str:
    """Deterministic multilingual fallback when LLM is unavailable."""
    msg_lower = message.lower()
    lang = norm_lang(language)

    responses = {
        "en": {
            "scholarship": (
                "Key Maharashtra & Central scholarships for students:\n"
                "• Rajarshi Chhatrapati Shahu Maharaj EBC Scholarship (mahadbt.maharashtra.gov.in) — 50% tuition & exam fee waiver (family income ≤ ₹8,00,000)\n"
                "• Dr. Panjabrao Deshmukh Hostel Allowance — ₹20,000–₹30,000/year for eligible students\n"
                "• Post Matric Scholarship (SC/ST/OBC/VJNT/SBC) via MahaDBT\n\n"
                "Always verify final eligibility on the official MahaDBT portal."
            ),
            "farmer": (
                "Key schemes for Maharashtra farmers:\n"
                "• Namo Shetkari Mahasanman Nidhi Yojana — ₹6,000/year state support\n"
                "• PM-KISAN — ₹6,000/year central income support\n\n"
                "Complete your profile and run AI Assessment for detailed eligibility."
            ),
            "health": (
                "Key health schemes in Maharashtra:\n"
                "• Mahatma Jyotirao Phule Jan Arogya Yojana (MJPJAY) — cashless cover up to ₹5,00,000/year for ration-card holder families (jeevandayee.gov.in)\n"
                "• Ayushman Bharat (PMJAY) — ₹5,00,000/year health coverage"
            ),
            "document": (
                "Common documents required for Maharashtra schemes:\n"
                "• Maharashtra Domicile Certificate\n"
                "• Income Certificate (from Tehsildar)\n"
                "• Aadhaar Card linked to Bank Account\n"
                "• Caste / Non-Creamy Layer Certificate (if applicable)\n\n"
                "Use Step 4 (Documents & OCR) for scheme-specific checklists."
            ),
            "default": (
                "I can help you discover Maharashtra and Central welfare schemes, check eligibility, "
                "review document checklists, and prepare your application roadmap in English, Hindi, or Marathi. "
                "What would you like to know?"
            ),
        },
        "hi": {
            "scholarship": (
                "महाराष्ट्र और केंद्र सरकार की प्रमुख छात्रवृत्ति योजनाएं:\n"
                "• राजर्षी छत्रपती शाहू महाराज शिक्षण शुल्क शिष्यवृत्ती (EBC) — वार्षिक आय ₹8,00,000 तक होने पर 50% ट्यूशन व परीक्षा शुल्क माफी (mahadbt.maharashtra.gov.in)\n"
                "• डॉ. पंजाबराव देशमुख वसतिगृह निर्वाह भत्ता — ₹20,000–₹30,000 प्रति वर्ष\n"
                "• पोस्ट-मैट्रिक छात्रवृत्ति (SC/ST/OBC/VJNT/SBC) — MahaDBT पोर्टल पर\n\n"
                "कृपया हमेशा आधिकारिक MahaDBT पोर्टल पर पात्रता की पुष्टि करें।"
            ),
            "farmer": (
                "महाराष्ट्र के किसानों के लिए प्रमुख योजनाएं:\n"
                "• नमो शेतकरी महासन्मान निधी योजना — ₹6,000 प्रति वर्ष राज्य सहायता\n"
                "• PM-KISAN — ₹6,000 प्रति वर्ष केंद्रीय सहायता\n\n"
                "सटीक पात्रता जानने के लिए अपनी प्रोफाइल पूरी करें और AI मूल्यांकन चलाएं।"
            ),
            "health": (
                "महाराष्ट्र की प्रमुख स्वास्थ्य योजनाएं:\n"
                "• महात्मा ज्योतिराव फुले जन आरोग्य योजना (MJPJAY) — राशन कार्ड धारक परिवारों के लिए ₹5,00,000/वर्ष तक कैशलेस उपचार (jeevandayee.gov.in)\n"
                "• आयुष्मान भारत (PMJAY) — ₹5,00,000/वर्ष स्वास्थ्य सुरक्षा"
            ),
            "document": (
                "महाराष्ट्र योजनाओं के लिए सामान्य आवश्यक दस्तावेज:\n"
                "• महाराष्ट्र अधिवास प्रमाणपत्र (Domicile)\n"
                "• तहसीलदार द्वारा जारी आय प्रमाणपत्र\n"
                "• बैंक खाते से लिंक आधार कार्ड\n"
                "• जाति / नॉन-क्रीमी लेयर प्रमाणपत्र (यदि लागू हो)\n\n"
                "योजना-वार सूची के लिए 'दस्तावेज़ और OCR' अनुभाग देखें।"
            ),
            "default": (
                "मैं आपको महाराष्ट्र और केंद्र सरकार की योजनाओं की खोज, पात्रता जांच, आवश्यक दस्तावेजों "
                "और आवेदन प्रक्रिया में हिंदी में मदद कर सकता हूं। आप किस योजना के बारे में जानना चाहते हैं?"
            ),
        },
        "mr": {
            "scholarship": (
                "महाराष्ट्र आणि केंद्र सरकारच्या प्रमुख शिष्यवृत्ती योजना:\n"
                "• राजर्षी छत्रपती शाहू महाराज शिक्षण शुल्क शिष्यवृत्ती योजना (EBC) — कौटुंबिक उत्पन्न ₹8,00,000 पर्यंत असल्यास 50% शिक्षण व परीक्षा शुल्क सवलत (mahadbt.maharashtra.gov.in)\n"
                "• डॉ. पंजाबराव देशमुख वसतिगृह निर्वाह भत्ता योजना — ₹20,000–₹30,000 प्रति वर्ष\n"
                "• मॅट्रिकोत्तर शिष्यवृत्ती (SC/ST/OBC/VJNT/SBC) — MahaDBT पोर्टलवर\n\n"
                "अंतिम पात्रतेसाठी नेहमी अधिकृत MahaDBT पोर्टलवर खात्री करा."
            ),
            "farmer": (
                "महाराष्ट्रातील शेतकऱ्यांसाठी प्रमुख योजना:\n"
                "• नमो शेतकरी महासन्मान निधी योजना — ₹6,000 प्रति वर्ष राज्य सहाय्य\n"
                "• PM-KISAN — ₹6,000 प्रति वर्ष केंद्रीय सहाय्य\n\n"
                "तुमची प्रोफाइल पूर्ण करा आणि अचूक पात्रतेसाठी AI मूल्यांकन चालवा."
            ),
            "health": (
                "महाराष्ट्रातील प्रमुख आरोग्य योजना:\n"
                "• महात्मा ज्योतिराव फुले जन आरोग्य योजना (MJPJAY) — शिधापत्रिका धारक कुटुंबांसाठी ₹5,00,000/वर्ष पर्यंत कॅशलेस उपचार (jeevandayee.gov.in)\n"
                "• आयुष्मान भारत (PMJAY) — ₹5,00,000/वर्ष आरोग्य विमा"
            ),
            "document": (
                "महाराष्ट्र योजनांसाठी लागणारी सामान्य कागदपत्रे:\n"
                "• महाराष्ट्र अधिवास प्रमाणपत्र (Domicile)\n"
                "• तहसीलदार यांचे उत्पन्न प्रमाणपत्र\n"
                "• बँक खात्याशी संलग्न आधार कार्ड\n"
                "• जात / नॉन-क्रीमी लेयर प्रमाणपत्र (लागू असल्यास)\n\n"
                "योजनानिहाय यादीसाठी 'कागदपत्रे व OCR' विभाग पहा."
            ),
            "default": (
                "मी तुम्हाला महाराष्ट्र आणि केंद्र सरकारच्या योजना शोधण्यात, पात्रता तपासण्यात, आवश्यक कागदपत्रे "
                "समजून घेण्यात आणि अर्ज प्रक्रियेत मराठीत मदत करू शकतो. तुम्हाला कोणत्या योजनेबद्दल माहिती हवी आहे?"
            ),
        },
    }

    lang_map = responses.get(lang, responses["en"])
    if any(k in msg_lower for k in ("scholarship", "student", "ebc", "mahadbt", "शिष्यवृत्ती", "छात्रवृत्ति", "शिक्षण")):
        return lang_map["scholarship"]
    if any(k in msg_lower for k in ("farmer", "kisan", "shetkari", "शेतकरी", "किसान", "कृषी")):
        return lang_map["farmer"]
    if any(k in msg_lower for k in ("health", "mjpjay", "ayushman", "आरोग्य", "स्वास्थ्य", "अस्पताल")):
        return lang_map["health"]
    if any(k in msg_lower for k in ("document", "certificate", "ocr", "कागदपत्र", "दस्तावेज", "प्रमाणपत्र")):
        return lang_map["document"]
    return lang_map["default"]


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """AI assistant chat endpoint."""
    session_id = request.session_id or str(uuid.uuid4())
    lang = detect_message_language(request.message, request.language)

    if session_id not in _conversations:
        _conversations[session_id] = []

    history = _conversations[session_id]

    # Load user profile context if available
    prof_res = await db.execute(select(CitizenProfile).where(CitizenProfile.user_id == user_id))
    db_prof = prof_res.scalar_one_or_none()
    profile_ctx = None
    if db_prof and db_prof.consent_given:
        profile_ctx = {
            "state": db_prof.state,
            "district": db_prof.district,
            "age": db_prof.age,
            "gender": db_prof.gender,
            "occupation": db_prof.occupation,
            "farmer_category": db_prof.farmer_category,
            "land_holding_acres": db_prof.land_holding_acres,
            "land_ownership_type": db_prof.land_ownership_type,
            "primary_crops": db_prof.primary_crops,
            "irrigation_source": db_prof.irrigation_source,
            "has_kcc": db_prof.has_kcc,
            "has_pm_kisan_registration": db_prof.has_pm_kisan_registration,
            "annual_income": db_prof.annual_income,
            "income_range": db_prof.income_range,
            "caste_category": db_prof.caste_category,
            "primary_goal": db_prof.primary_goal,
        }

    schemes = await get_all_schemes_from_db(db, active_only=True)
    if not schemes:
        schemes = SEED_SCHEMES

    agent_result = await run_autonomous_chat_agent(
        message=request.message,
        language=lang,
        conversation_history=history,
        schemes=schemes,
        saved_profile=profile_ctx,
    )
    response_text = agent_result["response"]

    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": response_text})
    _conversations[session_id] = history[-20:]

    return ChatResponse(
        response=response_text,
        language=lang,
        session_id=session_id,
        sources=agent_result["sources"],
        suggested_schemes=agent_result["suggested_schemes"],
        disclaimer=msg(lang, "disclaimer_chat"),
    )


@router.get("/history")
async def get_history(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get conversation history for a session."""
    return {
        "session_id": session_id,
        "messages": _conversations.get(session_id, []),
    }
