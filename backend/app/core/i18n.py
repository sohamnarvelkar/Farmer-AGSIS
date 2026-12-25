"""
AGSIS - Backend Multilingual Localization Helper (English, Hindi, Marathi)
Ensures agent outputs, eligibility explanations, roadmaps, disclaimers,
and assistant responses match the user's selected language.
"""
from typing import Dict

SUPPORTED_LANGUAGES = {"en", "hi", "mr"}


def norm_lang(lang: str) -> str:
    l = (lang or "en").lower().strip()
    return l if l in SUPPORTED_LANGUAGES else "en"


MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "disclaimer_workflow": (
            "AGSIS provides AI-assisted guidance only. All eligibility determinations and benefit approvals "
            "are made exclusively by the concerned government authority."
        ),
        "disclaimer_eligibility": (
            "IMPORTANT: This is an indicative assessment only. Final eligibility is determined by the government authority."
        ),
        "disclaimer_document": (
            "IMPORTANT: OCR text extraction is provided for convenience only. "
            "AGSIS does NOT authenticate documents or establish their legal validity."
        ),
        "disclaimer_application": (
            "AGSIS does NOT submit applications or make payments. This roadmap is for preparation guidance only. "
            "Deadlines are shown only when officially verified."
        ),
        "disclaimer_chat": (
            "AGSIS AI Assistant provides guidance based on publicly available scheme information. "
            "Always verify on the official government portal."
        ),
        "cond_income": "Annual Income",
        "cond_age": "Age",
        "cond_occupation": "Occupation",
        "cond_education": "Education Level",
        "cond_state": "State Residency",
        "cond_gender": "Gender",
        "cond_bpl": "BPL Status",
        "cond_caste": "Social / Caste Category",
        "income_unknown": "Annual income information not provided. Cannot verify income eligibility.",
        "income_satisfied": "Your income ({val}) is within the required limit ({req}).",
        "income_not_satisfied": "Your income ({val}) exceeds the required limit ({req}).",
        "age_unknown": "Age information not provided. Cannot verify age eligibility.",
        "age_satisfied": "Your age ({val}) meets the requirement ({req}).",
        "age_not_satisfied": "Your age ({val}) does not meet the requirement ({req}).",
        "occ_unknown": "Occupation not provided. Cannot verify occupational eligibility.",
        "occ_satisfied": "Your occupation ({val}) qualifies for this scheme.",
        "occ_not_satisfied": "This scheme is for {req}. Your occupation ({val}) does not match.",
        "edu_unknown": "Education level not provided. Cannot verify education requirement.",
        "edu_satisfied": "Your education ({val}) meets the minimum requirement.",
        "edu_not_satisfied": "Your education ({val}) is below the required level ({req}).",
        "state_unknown": "State not provided. Cannot verify residency requirement.",
        "state_satisfied": "You are a resident of {req} as required.",
        "state_not_satisfied": "This scheme is for residents of {req} only.",
        "gender_unknown": "Gender not provided.",
        "gender_satisfied": "Gender requirement met.",
        "gender_not_satisfied": "This scheme is for {req} applicants only.",
        "bpl_unknown": "BPL status not provided. Cannot verify requirement.",
        "bpl_satisfied": "BPL status verified as required.",
        "bpl_not_satisfied": "This scheme requires a valid BPL card.",
        "caste_unknown": "Caste category not provided. This scheme is restricted to {req}.",
        "caste_satisfied": "Your category ({val}) is eligible for this scheme ({req}).",
        "caste_not_satisfied": "This scheme is exclusively for {req} categories. Your profile lists {val}.",
        "special_confirmed": "Confirmed by user: {desc}",
        "special_needs_confirm": "Requires document/user confirmation: {desc}",
        "next_eligible_1": "Review the application requirements and prepare required documents.",
        "next_eligible_2": "Visit the official portal: {portal}",
        "next_potential_1": "Provide or confirm the missing/conditional details above.",
        "next_potential_2": "Contact the concerned department to verify your eligibility.",
        "next_not_eligible_1": "Review the eligibility criteria and check if any exception applies.",
        "next_not_eligible_2": "Explore other schemes tailored to your profile.",
        "final_summary": (
            "AGSIS has completed analysis for your profile. Found {total} relevant schemes: "
            "{eligible} appear eligible, {potential} require confirmation/additional details. "
            "Verification status: {vstatus}."
        ),
    },
    "hi": {
        "disclaimer_workflow": (
            "AGSIS केवल AI-सहायता प्राप्त मार्गदर्शन प्रदान करता है। "
            "अंतिम पात्रता और लाभ स्वीकृति का निर्णय केवल संबंधित सरकारी प्राधिकरण द्वारा किया जाता है।"
        ),
        "disclaimer_eligibility": (
            "महत्वपूर्ण: यह केवल एक संकेतात्मक मूल्यांकन है। अंतिम पात्रता सरकारी प्राधिकरण द्वारा निर्धारित की जाती है।"
        ),
        "disclaimer_document": (
            "महत्वपूर्ण: OCR पाठ निष्कर्षण केवल आपकी सुविधा के लिए है। "
            "AGSIS दस्तावेजों को प्रमाणित नहीं करता और न ही उनकी कानूनी वैधता स्थापित करता है।"
        ),
        "disclaimer_application": (
            "AGSIS आवेदन जमा नहीं करता और न ही कोई भुगतान करता है। यह रोडमैप केवल तैयारी मार्गदर्शन के लिए है। "
            "अंतिम तिथि केवल आधिकारिक रूप से सत्यापित होने पर ही दिखाई जाती है।"
        ),
        "disclaimer_chat": (
            "AGSIS AI सहायक सार्वजनिक सरकारी योजना जानकारी के आधार पर मार्गदर्शन देता है। "
            "कृपया हमेशा आधिकारिक सरकारी पोर्टल पर सत्यापन करें।"
        ),
        "cond_income": "वार्षिक पारिवारिक आय",
        "cond_age": "आयु",
        "cond_occupation": "व्यवसाय",
        "cond_education": "शिक्षा स्तर",
        "cond_state": "राज्य निवास",
        "cond_gender": "लिंग",
        "cond_bpl": "BPL स्थिति",
        "cond_caste": "सामाजिक / जाति श्रेणी",
        "income_unknown": "वार्षिक आय की जानकारी उपलब्ध नहीं है। आय पात्रता की पुष्टि नहीं हो सकी।",
        "income_satisfied": "आपकी आय ({val}) निर्धारित सीमा ({req}) के भीतर है।",
        "income_not_satisfied": "आपकी आय ({val}) निर्धारित सीमा ({req}) से अधिक है।",
        "age_unknown": "आयु की जानकारी नहीं दी गई है। आयु पात्रता सत्यापित नहीं हो सकी।",
        "age_satisfied": "आपकी आयु ({val}) आवश्यक सीमा ({req}) के अनुरूप है।",
        "age_not_satisfied": "आपकी आयु ({val}) आवश्यक सीमा ({req}) को पूरा नहीं करती।",
        "occ_unknown": "व्यवसाय नहीं बताया गया है। व्यावसायिक पात्रता सत्यापित नहीं हो सकी।",
        "occ_satisfied": "आपका व्यवसाय ({val}) इस योजना के लिए उपयुक्त है।",
        "occ_not_satisfied": "यह योजना केवल {req} के लिए है। आपका व्यवसाय ({val}) मेल नहीं खाता।",
        "edu_unknown": "शिक्षा स्तर नहीं बताया गया है। शैक्षिक पात्रता सत्यापित नहीं हो सकी।",
        "edu_satisfied": "आपकी शिक्षा ({val}) न्यूनतम आवश्यकता को पूरा करती है।",
        "edu_not_satisfied": "आपकी शिक्षा ({val}) आवश्यक स्तर ({req}) से कम है।",
        "state_unknown": "राज्य नहीं बताया गया है। निवास पात्रता सत्यापित नहीं हो सकी।",
        "state_satisfied": "आप आवश्यकतानुसार {req} के निवासी हैं।",
        "state_not_satisfied": "यह योजना केवल {req} के निवासियों के लिए है।",
        "gender_unknown": "लिंग की जानकारी नहीं दी गई है।",
        "gender_satisfied": "लिंग पात्रता पूरी होती है।",
        "gender_not_satisfied": "यह योजना केवल {req} आवेदकों के लिए है।",
        "bpl_unknown": "BPL स्थिति नहीं बताई गई है।",
        "bpl_satisfied": "आवश्यकतानुसार BPL स्थिति सत्यापित है।",
        "bpl_not_satisfied": "इस योजना के लिए वैध BPL कार्ड आवश्यक है।",
        "caste_unknown": "जाति श्रेणी नहीं बताई गई है। यह योजना {req} के लिए है।",
        "caste_satisfied": "आपकी श्रेणी ({val}) इस योजना ({req}) के लिए पात्र है।",
        "caste_not_satisfied": "यह योजना केवल {req} श्रेणियों के लिए है। आपकी प्रोफाइल में {val} दर्ज है।",
        "special_confirmed": "उपयोगकर्ता द्वारा पुष्टि की गई: {desc}",
        "special_needs_confirm": "दस्तावेज़/उपयोगकर्ता पुष्टि आवश्यक है: {desc}",
        "next_eligible_1": "आवेदन आवश्यकताएं देखें और जरूरी दस्तावेज तैयार करें।",
        "next_eligible_2": "आधिकारिक पोर्टल पर जाएं: {portal}",
        "next_potential_1": "सटीक मूल्यांकन के लिए ऊपर दी गई अनुपलब्ध या शर्तीय जानकारी की पुष्टि करें।",
        "next_potential_2": "पात्रता की पुष्टि के लिए संबंधित विभाग से संपर्क करें।",
        "next_not_eligible_1": "पात्रता मानदंड जांचें और देखें कि क्या कोई अपवाद लागू होता है।",
        "next_not_eligible_2": "अपनी प्रोफाइल के अनुकूल अन्य योजनाएं देखें।",
        "final_summary": (
            "AGSIS ने आपकी प्रोफाइल का विश्लेषण पूरा कर लिया है। {total} प्रासंगिक योजनाएं मिलीं: "
            "{eligible} पात्र प्रतीत होती हैं, {potential} के लिए अतिरिक्त पुष्टि आवश्यक है। "
            "सत्यापन स्थिति: {vstatus}।"
        ),
    },
    "mr": {
        "disclaimer_workflow": (
            "AGSIS केवळ AI-सहाय्यित मार्गदर्शन प्रदान करते. "
            "अंतिम पात्रता आणि लाभ मंजुरीचा निर्णय केवळ संबंधित सरकारी प्राधिकरणाकडून घेतला जातो."
        ),
        "disclaimer_eligibility": (
            "महत्त्वाचे: हे केवळ सूचक मूल्यांकन आहे. अंतिम पात्रता सरकारी प्राधिकरणाद्वारे निश्चित केली जाते."
        ),
        "disclaimer_document": (
            "महत्त्वाचे: OCR मजकूर काढणे केवळ तुमच्या सोयीसाठी आहे. "
            "AGSIS कागदपत्रे प्रमाणित करत नाही किंवा त्यांची कायदेशीर वैधता सिद्ध करत नाही."
        ),
        "disclaimer_application": (
            "AGSIS अर्ज सादर करत नाही किंवा कोणतेही पेमेंट करत नाही. हा रोडमॅप केवळ पूर्वतयारी मार्गदर्शनासाठी आहे. "
            "अंतिम मुदत केवळ अधिकृतपणे सत्यापित असल्यास दाखवली जाते."
        ),
        "disclaimer_chat": (
            "AGSIS AI सहाय्यक उपलब्ध सरकारी योजना माहितीच्या आधारे मार्गदर्शन करतो. "
            "कृपया नेहमी अधिकृत सरकारी पोर्टलवर खात्री करा."
        ),
        "cond_income": "वार्षिक कौटुंबिक उत्पन्न",
        "cond_age": "वय",
        "cond_occupation": "व्यवसाय",
        "cond_education": "शिक्षण स्तर",
        "cond_state": "राज्य रहिवास",
        "cond_gender": "लिंग",
        "cond_bpl": "BPL स्थिती",
        "cond_caste": "सामाजिक / जात प्रवर्ग",
        "income_unknown": "वार्षिक उत्पन्नाची माहिती दिलेली नाही. उत्पन्न पात्रता तपासता आली नाही.",
        "income_satisfied": "तुमचे उत्पन्न ({val}) विहित मर्यादेत ({req}) आहे.",
        "income_not_satisfied": "तुमचे उत्पन्न ({val}) विहित मर्यादेपेक्षा ({req}) जास्त आहे.",
        "age_unknown": "वय दिलेले नाही. वय पात्रता तपासता आली नाही.",
        "age_satisfied": "तुमचे वय ({val}) आवश्यक अटीनुसार ({req}) आहे.",
        "age_not_satisfied": "तुमचे वय ({val}) आवश्यक मर्यादा ({req}) पूर्ण करत नाही.",
        "occ_unknown": "व्यवसाय दिलेला नाही. व्यावसायिक पात्रता तपासता आली नाही.",
        "occ_satisfied": "तुमचा व्यवसाय ({val}) या योजनेसाठी पात्र आहे.",
        "occ_not_satisfied": "ही योजना केवळ {req} साठी आहे. तुमचा व्यवसाय ({val}) जुळत नाही.",
        "edu_unknown": "शिक्षण स्तर दिलेला नाही. शैक्षणिक पात्रता तपासता आली नाही.",
        "edu_satisfied": "तुमचे शिक्षण ({val}) किमान आवश्यकता पूर्ण करते.",
        "edu_not_satisfied": "तुमचे शिक्षण ({val}) आवश्यक स्तरापेक्षा ({req}) कमी आहे.",
        "state_unknown": "राज्य दिलेले नाही. रहिवासी अट तपासता आली नाही.",
        "state_satisfied": "आवश्यकतेनुसार तुम्ही {req} चे रहिवासी आहात.",
        "state_not_satisfied": "ही योजना केवळ {req} च्या रहिवाशांसाठी आहे.",
        "gender_unknown": "लिंग माहिती दिलेली नाही.",
        "gender_satisfied": "लिंग पात्रता पूर्ण होते.",
        "gender_not_satisfied": "ही योजना केवळ {req} अर्जदारांसाठी आहे.",
        "bpl_unknown": "BPL स्थिती दिलेली नाही.",
        "bpl_satisfied": "आवश्यकतेनुसार BPL स्थिती सत्यापित आहे.",
        "bpl_not_satisfied": "या योजनेसाठी वैध BPL कार्ड आवश्यक आहे.",
        "caste_unknown": "जात प्रवर्ग दिलेला नाही. ही योजना {req} साठी मर्यादित आहे.",
        "caste_satisfied": "तुमचा प्रवर्ग ({val}) या योजनेसाठी ({req}) पात्र आहे.",
        "caste_not_satisfied": "ही योजना केवळ {req} प्रवर्गांसाठी आहे. तुमच्या प्रोफाइलमध्ये {val} नमूद आहे.",
        "special_confirmed": "वापरकर्त्याने पुष्टी केली: {desc}",
        "special_needs_confirm": "कागदपत्र / वापरकर्ता पुष्टी आवश्यक: {desc}",
        "next_eligible_1": "अर्जाच्या अटी तपासा आणि आवश्यक कागदपत्रे तयार ठेवा.",
        "next_eligible_2": "अधिकृत पोर्टलला भेट द्या: {portal}",
        "next_potential_1": "अचूक मूल्यांकनासाठी वरील अपूर्ण किंवा अटींची पुष्टी करा.",
        "next_potential_2": "पात्रतेची खात्री करण्यासाठी संबंधित विभागाशी संपर्क साधा.",
        "next_not_eligible_1": "पात्रता निकष तपासा आणि कोणताही अपवाद लागू होतो का ते पहा.",
        "next_not_eligible_2": "तुमच्या प्रोफाइलसाठी योग्य इतर योजना पहा.",
        "final_summary": (
            "AGSIS ने तुमच्या प्रोफाइलचे विश्लेषण पूर्ण केले आहे. {total} संबंधित योजना आढळल्या: "
            "{eligible} पात्र दिसत आहेत, {potential} साठी अतिरिक्त पुष्टी आवश्यक आहे. "
            "सत्यापन स्थिती: {vstatus}."
        ),
    },
}


def msg(lang: str, key: str, **kwargs) -> str:
    l = norm_lang(lang)
    template = MESSAGES.get(l, MESSAGES["en"]).get(key) or MESSAGES["en"].get(key, key)
    return template.format(**kwargs) if kwargs else template
