"""
AGSIS - Agent 3: Eligibility Assessment Agent
Deterministic rule evaluation + LLM interpretation for complex conditions.
"""
import logging
from typing import Optional, Any, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from langsmith import traceable

from app.graph.state import AGSISWorkflowState, ConditionResult, SchemeEligibilityResult
from app.services.scheme_seed import SEED_SCHEMES
from app.core.llm import invoke_structured_llm
from app.core.i18n import msg, norm_lang

logger = logging.getLogger("agsis.agents.eligibility")


class SchemeSummaryExplanation(BaseModel):
    scheme_id: str
    plain_language_note: str


class EligibilityLLMOutput(BaseModel):
    """Structured LLM output for plain-language eligibility explanations."""
    explanations: List[SchemeSummaryExplanation] = Field(default_factory=list)

EDUCATION_ORDER = [
    "no_formal", "primary", "secondary", "higher_secondary",
    "undergraduate", "postgraduate", "doctorate", "vocational"
]

CASTE_CATEGORIES = {"GENERAL", "GEN", "EWS", "OBC", "SC", "ST"}


def _eval_numeric(profile_val: Optional[float], operator: str, threshold: float) -> Optional[bool]:
    """Deterministically evaluate numeric conditions."""
    if profile_val is None:
        return None  # UNKNOWN
    ops = {
        "lte": profile_val <= threshold,
        "lt": profile_val < threshold,
        "gte": profile_val >= threshold,
        "gt": profile_val > threshold,
        "eq": abs(profile_val - threshold) < 0.01,
    }
    return ops.get(operator)


def _eval_income(profile: dict, rule: dict) -> ConditionResult:
    max_income = rule.get("max_annual_income")
    min_income = rule.get("min_annual_income")
    profile_income = profile.get("annual_income")
    income_range = profile.get("income_range", "")

    # Build explanation
    if profile_income is not None:
        display_val = f"₹{profile_income:,.0f}/year"
    elif income_range:
        display_val = income_range
    else:
        display_val = None

    if max_income is not None:
        result = _eval_numeric(profile_income, "lte", max_income)
        required = f"≤ ₹{max_income:,.0f}/year"
        if result is None:
            return ConditionResult(
                condition="Annual Income",
                state="UNKNOWN",
                profile_value=display_val,
                required_value=required,
                explanation="Annual income information not provided. Cannot verify income eligibility.",
                evidence_reference=rule.get("source_reference"),
            )
        elif result:
            return ConditionResult(
                condition="Annual Income",
                state="SATISFIED",
                profile_value=display_val,
                required_value=required,
                explanation=f"Your income ({display_val}) is within the required limit ({required}).",
                evidence_reference=rule.get("source_reference"),
            )
        else:
            return ConditionResult(
                condition="Annual Income",
                state="NOT_SATISFIED",
                profile_value=display_val,
                required_value=required,
                explanation=f"Your income ({display_val}) exceeds the required limit ({required}).",
                evidence_reference=rule.get("source_reference"),
            )

    return None


def _eval_caste_category(profile: dict, rule: dict) -> Optional[ConditionResult]:
    required_categories = rule.get("caste_categories")
    if not required_categories:
        return None

    required_upper = [c.upper() for c in required_categories]
    required_str = " / ".join(required_upper)
    profile_caste = (profile.get("caste_category") or "").strip().upper()

    if not profile_caste:
        return ConditionResult(
            condition="Social / Caste Category",
            state="UNKNOWN",
            profile_value=None,
            required_value=required_str,
            explanation=f"Caste category not provided. This scheme is restricted to {required_str}.",
            evidence_reference=rule.get("source_reference"),
        )

    if profile_caste in required_upper:
        return ConditionResult(
            condition="Social / Caste Category",
            state="SATISFIED",
            profile_value=profile_caste,
            required_value=required_str,
            explanation=f"Your category ({profile_caste}) is eligible for this scheme ({required_str}).",
            evidence_reference=rule.get("source_reference"),
        )

    return ConditionResult(
        condition="Social / Caste Category",
        state="NOT_SATISFIED",
        profile_value=profile_caste,
        required_value=required_str,
        explanation=f"This scheme is exclusively for {required_str} categories. Your profile lists {profile_caste}.",
        evidence_reference=rule.get("source_reference"),
    )


def _eval_special_conditions(profile: dict, scheme: dict) -> List[ConditionResult]:
    """Evaluate scheme-specific conditions that require document/authority confirmation."""
    rules = scheme.get("eligibility_rules", {})
    special = rules.get("special_conditions") or []
    scheme_id = scheme.get("id", "")

    if not special:
        special = []

    results: List[ConditionResult] = []
    ctx = profile.get("additional_context") or {}
    for item in special:
        if isinstance(item, tuple):
            cond_name, cond_desc = item
        elif isinstance(item, dict):
            cond_name, cond_desc = item.get("name", "Additional Criterion"), item.get("description", "")
        else:
            cond_name, cond_desc = "Additional Criterion", str(item)

        if ctx.get(cond_name) is True or ctx.get(cond_desc) is True:
            results.append(ConditionResult(
                condition=cond_name,
                state="SATISFIED",
                profile_value="Confirmed",
                required_value=cond_desc,
                explanation=f"Confirmed by user: {cond_desc}",
                evidence_reference=rules.get("source_reference"),
            ))
        else:
            results.append(ConditionResult(
                condition=cond_name,
                state="NEEDS_INTERPRETATION",
                profile_value="Needs confirmation",
                required_value=cond_desc,
                explanation=f"Requires document/user confirmation: {cond_desc}",
                evidence_reference=rules.get("source_reference"),
            ))
    return results


def _eval_age(profile: dict, rule: dict) -> Optional[ConditionResult]:
    min_age = rule.get("min_age")
    max_age = rule.get("max_age")
    profile_age = profile.get("age")

    if min_age is None and max_age is None:
        return None

    required_parts = []
    if min_age is not None:
        required_parts.append(f"≥ {min_age} years")
    if max_age is not None:
        required_parts.append(f"≤ {max_age} years")
    required_str = " and ".join(required_parts)

    if profile_age is None:
        return ConditionResult(
            condition="Age",
            state="UNKNOWN",
            profile_value=None,
            required_value=required_str,
            explanation="Age information not provided. Cannot verify age eligibility.",
            evidence_reference=rule.get("source_reference"),
        )

    satisfied = True
    if min_age is not None and profile_age < min_age:
        satisfied = False
    if max_age is not None and profile_age > max_age:
        satisfied = False

    if satisfied:
        return ConditionResult(
            condition="Age",
            state="SATISFIED",
            profile_value=f"{profile_age} years",
            required_value=required_str,
            explanation=f"Your age ({profile_age} years) meets the requirement ({required_str}).",
            evidence_reference=rule.get("source_reference"),
        )
    else:
        return ConditionResult(
            condition="Age",
            state="NOT_SATISFIED",
            profile_value=f"{profile_age} years",
            required_value=required_str,
            explanation=f"Your age ({profile_age} years) does not meet the requirement ({required_str}).",
            evidence_reference=rule.get("source_reference"),
        )


def _eval_occupation(profile: dict, rule: dict) -> Optional[ConditionResult]:
    required_occupations = rule.get("occupations", [])
    if not required_occupations:
        return None

    profile_occ = profile.get("occupation", "")
    required_str = " / ".join(o.replace("_", " ").title() for o in required_occupations)

    if not profile_occ:
        return ConditionResult(
            condition="Occupation",
            state="UNKNOWN",
            profile_value=None,
            required_value=required_str,
            explanation="Occupation not provided. Cannot verify occupational eligibility.",
            evidence_reference=rule.get("source_reference"),
        )

    if profile_occ in required_occupations:
        return ConditionResult(
            condition="Occupation",
            state="SATISFIED",
            profile_value=profile_occ.replace("_", " ").title(),
            required_value=required_str,
            explanation=f"Your occupation ({profile_occ.replace('_', ' ').title()}) qualifies for this scheme.",
            evidence_reference=rule.get("source_reference"),
        )
    else:
        return ConditionResult(
            condition="Occupation",
            state="NOT_SATISFIED",
            profile_value=profile_occ.replace("_", " ").title(),
            required_value=required_str,
            explanation=f"This scheme is for {required_str}. Your occupation ({profile_occ.replace('_', ' ').title()}) does not match.",
            evidence_reference=rule.get("source_reference"),
        )


def _eval_education(profile: dict, rule: dict) -> Optional[ConditionResult]:
    min_edu = rule.get("min_education")
    if not min_edu:
        return None

    profile_edu = profile.get("education_level", "")
    required_str = min_edu.replace("_", " ").title()

    if not profile_edu:
        return ConditionResult(
            condition="Education Level",
            state="UNKNOWN",
            profile_value=None,
            required_value=f"At least {required_str}",
            explanation="Education level not provided. Cannot verify education requirement.",
            evidence_reference=rule.get("source_reference"),
        )

    if profile_edu not in EDUCATION_ORDER or min_edu not in EDUCATION_ORDER:
        return ConditionResult(
            condition="Education Level",
            state="NEEDS_INTERPRETATION",
            profile_value=profile_edu,
            required_value=min_edu,
            explanation="Education level comparison requires manual review.",
            evidence_reference=rule.get("source_reference"),
        )

    if EDUCATION_ORDER.index(profile_edu) >= EDUCATION_ORDER.index(min_edu):
        return ConditionResult(
            condition="Education Level",
            state="SATISFIED",
            profile_value=profile_edu.replace("_", " ").title(),
            required_value=f"At least {required_str}",
            explanation=f"Your education ({profile_edu.replace('_', ' ').title()}) meets the minimum requirement.",
            evidence_reference=rule.get("source_reference"),
        )
    else:
        return ConditionResult(
            condition="Education Level",
            state="NOT_SATISFIED",
            profile_value=profile_edu.replace("_", " ").title(),
            required_value=f"At least {required_str}",
            explanation=f"Your education ({profile_edu.replace('_', ' ').title()}) is below the required level ({required_str}).",
            evidence_reference=rule.get("source_reference"),
        )


def _eval_state(profile: dict, rule: dict) -> Optional[ConditionResult]:
    required_state = rule.get("state")
    jurisdiction = rule.get("jurisdiction", "central")

    if jurisdiction == "central" or not required_state:
        return None  # Central schemes available everywhere

    profile_state = profile.get("state", "")
    if not profile_state:
        return ConditionResult(
            condition="State Residency",
            state="UNKNOWN",
            profile_value=None,
            required_value=required_state.replace("_", " ").title(),
            explanation="State not provided. Cannot verify residency requirement.",
            evidence_reference=rule.get("source_reference"),
        )

    if profile_state.lower().replace(" ", "_") == required_state.lower().replace(" ", "_"):
        return ConditionResult(
            condition="State Residency",
            state="SATISFIED",
            profile_value=profile_state.replace("_", " ").title(),
            required_value=required_state.replace("_", " ").title(),
            explanation=f"You are a resident of {required_state.replace('_', ' ').title()} as required.",
            evidence_reference=rule.get("source_reference"),
        )
    else:
        return ConditionResult(
            condition="State Residency",
            state="NOT_SATISFIED",
            profile_value=profile_state.replace("_", " ").title(),
            required_value=required_state.replace("_", " ").title(),
            explanation=f"This scheme is for residents of {required_state.replace('_', ' ').title()} only.",
            evidence_reference=rule.get("source_reference"),
        )


def _eval_gender(profile: dict, rule: dict) -> Optional[ConditionResult]:
    required_gender = rule.get("gender")
    if not required_gender:
        return None

    profile_gender = profile.get("gender", "")
    if not profile_gender:
        return ConditionResult(
            condition="Gender",
            state="UNKNOWN",
            profile_value=None,
            required_value=required_gender.title(),
            explanation="Gender not provided.",
            evidence_reference=rule.get("source_reference"),
        )

    if profile_gender.lower() == required_gender.lower():
        return ConditionResult(
            condition="Gender",
            state="SATISFIED",
            profile_value=profile_gender.title(),
            required_value=required_gender.title(),
            explanation="Gender requirement met.",
            evidence_reference=rule.get("source_reference"),
        )
    else:
        return ConditionResult(
            condition="Gender",
            state="NOT_SATISFIED",
            profile_value=profile_gender.title(),
            required_value=required_gender.title(),
            explanation=f"This scheme is for {required_gender} applicants only.",
            evidence_reference=rule.get("source_reference"),
        )


def _eval_land_holding(profile: dict, rule: dict) -> Optional[ConditionResult]:
    min_land = rule.get("min_land_acres")
    max_land = rule.get("max_land_acres")
    if min_land is None and max_land is None:
        return None

    acres = profile.get("land_holding_acres")
    req_parts = []
    if min_land is not None:
        req_parts.append(f"≥ {min_land} acres")
    if max_land is not None:
        req_parts.append(f"≤ {max_land} acres")
    req_str = " and ".join(req_parts)

    if acres is None:
        return ConditionResult(
            condition="Land Holding (Acres)",
            state="UNKNOWN",
            profile_value=None,
            required_value=req_str,
            explanation="Land holding (in acres) not provided. Cannot verify landholding eligibility.",
            evidence_reference=rule.get("source_reference"),
        )

    ok = True
    if min_land is not None and acres < min_land:
        ok = False
    if max_land is not None and acres > max_land:
        ok = False

    if ok:
        return ConditionResult(
            condition="Land Holding (Acres)",
            state="SATISFIED",
            profile_value=f"{acres} acres",
            required_value=req_str,
            explanation=f"Your land holding ({acres} acres) satisfies the requirement ({req_str}).",
            evidence_reference=rule.get("source_reference"),
        )
    return ConditionResult(
        condition="Land Holding (Acres)",
        state="NOT_SATISFIED",
        profile_value=f"{acres} acres",
        required_value=req_str,
        explanation=f"Your land holding ({acres} acres) does not meet the requirement ({req_str}).",
        evidence_reference=rule.get("source_reference"),
    )


def _eval_land_ownership(profile: dict, rule: dict) -> Optional[ConditionResult]:
    req_types = rule.get("land_ownership_types") or []
    if not req_types:
        return None

    ownership = (profile.get("land_ownership_type") or "").lower()
    req_str = " / ".join(t.replace("_", " ").title() for t in req_types)
    if not ownership:
        return ConditionResult(
            condition="Land Ownership Type",
            state="UNKNOWN",
            profile_value=None,
            required_value=req_str,
            explanation="Land ownership type (Owned / Leased / Sharecropper) not provided.",
            evidence_reference=rule.get("source_reference"),
        )
    if ownership in [t.lower() for t in req_types]:
        return ConditionResult(
            condition="Land Ownership Type",
            state="SATISFIED",
            profile_value=ownership.replace("_", " ").title(),
            required_value=req_str,
            explanation=f"Your land ownership ({ownership.replace('_', ' ').title()}) is eligible.",
            evidence_reference=rule.get("source_reference"),
        )
    return ConditionResult(
        condition="Land Ownership Type",
        state="NOT_SATISFIED",
        profile_value=ownership.replace("_", " ").title(),
        required_value=req_str,
        explanation=f"This scheme requires {req_str} land ownership.",
        evidence_reference=rule.get("source_reference"),
    )


def _eval_bpl(profile: dict, rule: dict) -> Optional[ConditionResult]:
    requires_bpl = rule.get("requires_bpl")
    if requires_bpl is None:
        return None

    is_bpl = profile.get("is_bpl")
    if is_bpl is None:
        return ConditionResult(
            condition="BPL Status",
            state="UNKNOWN",
            profile_value=None,
            required_value="BPL card holder",
            explanation="BPL status not provided. Cannot verify requirement.",
            evidence_reference=rule.get("source_reference"),
        )

    if is_bpl and requires_bpl:
        return ConditionResult(
            condition="BPL Status",
            state="SATISFIED",
            profile_value="BPL card holder",
            required_value="BPL card holder",
            explanation="BPL status verified as required.",
            evidence_reference=rule.get("source_reference"),
        )
    elif not is_bpl and requires_bpl:
        return ConditionResult(
            condition="BPL Status",
            state="NOT_SATISFIED",
            profile_value="Not BPL",
            required_value="BPL card holder",
            explanation="This scheme requires a valid BPL card.",
            evidence_reference=rule.get("source_reference"),
        )
    return None


def _localize_condition(cond: ConditionResult, lang: str) -> ConditionResult:
    if lang == "en":
        return cond
    name_map = {
        "Annual Income": "cond_income",
        "Age": "cond_age",
        "Occupation": "cond_occupation",
        "Education Level": "cond_education",
        "State Residency": "cond_state",
        "Gender": "cond_gender",
        "BPL Status": "cond_bpl",
        "Social / Caste Category": "cond_caste",
    }
    key = name_map.get(cond["condition"])
    if key:
        cond["condition"] = msg(lang, key)
    st = cond["state"]
    val = cond.get("profile_value")
    req = cond.get("required_value")
    if key == "cond_income":
        cond["explanation"] = msg(lang, f"income_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_age":
        cond["explanation"] = msg(lang, f"age_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_occupation":
        cond["explanation"] = msg(lang, f"occ_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_education":
        cond["explanation"] = msg(lang, f"edu_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_state":
        cond["explanation"] = msg(lang, f"state_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_gender":
        cond["explanation"] = msg(lang, f"gender_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_bpl":
        cond["explanation"] = msg(lang, f"bpl_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif key == "cond_caste":
        cond["explanation"] = msg(lang, f"caste_{st.lower()}", val=val, req=req) if st in ("SATISFIED", "NOT_SATISFIED", "UNKNOWN") else cond["explanation"]
    elif st == "NEEDS_INTERPRETATION":
        cond["explanation"] = msg(lang, "special_needs_confirm", desc=req or "")
    return cond


def assess_scheme_eligibility(scheme: dict, profile: dict, language: str = "en") -> SchemeEligibilityResult:
    """
    Deterministically assess eligibility for a single scheme.
    Returns structured result with per-condition states.
    """
    rules = scheme.get("eligibility_rules", {})
    conditions = []
    missing_info = []
    warnings = []

    # 1. Income
    income_result = _eval_income(profile, rules)
    if income_result:
        conditions.append(income_result)
        if income_result["state"] == "UNKNOWN":
            missing_info.append("Annual household income")

    # 2. Age
    age_result = _eval_age(profile, rules)
    if age_result:
        conditions.append(age_result)
        if age_result["state"] == "UNKNOWN":
            missing_info.append("Age")

    # 3. Occupation
    occ_result = _eval_occupation(profile, rules)
    if occ_result:
        conditions.append(occ_result)
        if occ_result["state"] == "UNKNOWN":
            missing_info.append("Occupation")

    # 4. Education
    edu_result = _eval_education(profile, rules)
    if edu_result:
        conditions.append(edu_result)
        if edu_result["state"] == "UNKNOWN":
            missing_info.append("Education level")

    # 5. State
    state_result = _eval_state(profile, rules)
    if state_result:
        conditions.append(state_result)
        if state_result["state"] == "UNKNOWN":
            missing_info.append("State of residence")

    # 6. Gender
    gender_result = _eval_gender(profile, rules)
    if gender_result:
        conditions.append(gender_result)

    # 7. BPL
    bpl_result = _eval_bpl(profile, rules)
    if bpl_result:
        conditions.append(bpl_result)
        if bpl_result["state"] == "UNKNOWN":
            missing_info.append("BPL card status")

    # 8. Caste / Social Category
    caste_result = _eval_caste_category(profile, rules)
    if caste_result:
        conditions.append(caste_result)
        if caste_result["state"] == "UNKNOWN":
            missing_info.append("Social / Caste category")

    # 8b. Land Holding (Acres)
    land_result = _eval_land_holding(profile, rules)
    if land_result:
        conditions.append(land_result)
        if land_result["state"] == "UNKNOWN":
            missing_info.append("Land holding (acres)")

    # 8c. Land Ownership Type
    ownership_result = _eval_land_ownership(profile, rules)
    if ownership_result:
        conditions.append(ownership_result)
        if ownership_result["state"] == "UNKNOWN":
            missing_info.append("Land ownership type")

    # 9. Scheme-specific special conditions
    special_results = _eval_special_conditions(profile, scheme)
    conditions.extend(special_results)

    # ─── Determine overall status ───────────────────────────────
    satisfied = [c for c in conditions if c["state"] == "SATISFIED"]
    not_satisfied = [c for c in conditions if c["state"] == "NOT_SATISFIED"]
    unknown = [c for c in conditions if c["state"] == "UNKNOWN"]
    needs_interp = [c for c in conditions if c["state"] == "NEEDS_INTERPRETATION"]

    if not_satisfied:
        overall = "NOT_ELIGIBLE"
        warnings.append(
            f"{len(not_satisfied)} eligibility condition(s) not met. "
            "You may not be eligible for this scheme based on the information provided."
        )
    elif unknown or needs_interp:
        overall = "POTENTIALLY_ELIGIBLE"
        if unknown:
            warnings.append(
                f"{len(unknown)} condition(s) could not be evaluated due to missing profile information."
            )
        if needs_interp:
            warnings.append(
                f"{len(needs_interp)} scheme-specific condition(s) require document or authority confirmation."
            )
    elif satisfied:
        overall = "ELIGIBLE"
    else:
        overall = "INSUFFICIENT_INFO"

    # Next steps
    lang = norm_lang(language)
    conditions = [_localize_condition(c, lang) for c in conditions]
    next_steps = []
    if overall == "ELIGIBLE":
        next_steps.append(msg(lang, "next_eligible_1"))
        next_steps.append(msg(lang, "next_eligible_2", portal=scheme.get("official_portal_url", "")))
    elif overall == "POTENTIALLY_ELIGIBLE":
        next_steps.append(msg(lang, "next_potential_1"))
        next_steps.append(msg(lang, "next_potential_2"))
    elif overall == "NOT_ELIGIBLE":
        next_steps.append(msg(lang, "next_not_eligible_1"))
        next_steps.append(msg(lang, "next_not_eligible_2"))

    next_steps.append(msg(lang, "disclaimer_eligibility"))

    return SchemeEligibilityResult(
        scheme_id=scheme["id"],
        scheme_name=scheme["scheme_name"],
        overall_status=overall,
        conditions=conditions,
        missing_information=missing_info,
        next_steps=next_steps,
        warnings=warnings,
    )


@traceable(name="EligibilityAssessmentAgent", run_type="chain")
def run_eligibility_assessment_agent(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """
    Agent 3: Eligibility Assessment Agent
    Evaluates citizen profile against each candidate scheme's rules.
    """
    agent_start = datetime.now(timezone.utc)
    logger.info(f"[EligibilityAssessmentAgent] Starting for session {state.get('session_id')}")

    statuses = list(state.get("agent_statuses", []))
    statuses.append({
        "agent_name": "EligibilityAssessmentAgent",
        "status": "running",
        "started_at": agent_start.isoformat(),
        "completed_at": None,
        "output_summary": None,
        "execution_time_ms": None,
        "error": None,
    })

    try:
        profile = state.get("citizen_profile", {})
        candidates = state.get("candidate_schemes", [])

        # Build scheme lookup from seed data
        scheme_lookup = {s["id"]: s for s in SEED_SCHEMES}

        results = []
        for candidate in candidates:
            scheme_id = candidate.get("scheme_id", "")
            scheme = scheme_lookup.get(scheme_id)
            if scheme:
                result = assess_scheme_eligibility(scheme, profile, language=state.get("language", "en"))
                results.append(result)
            else:
                # Scheme not in seed — insufficient info
                results.append(SchemeEligibilityResult(
                    scheme_id=scheme_id,
                    scheme_name=candidate.get("scheme_name", "Unknown"),
                    overall_status="INSUFFICIENT_INFO",
                    conditions=[],
                    missing_information=["Scheme eligibility rules not available in knowledge base."],
                    next_steps=["Please check the official scheme portal for eligibility criteria."],
                    warnings=["Eligibility could not be assessed without scheme data."],
                ))

        # Sort results so Eligible and Potentially Eligible appear first
        priority = {"ELIGIBLE": 0, "POTENTIALLY_ELIGIBLE": 1, "INSUFFICIENT_INFO": 2, "NOT_ELIGIBLE": 3}
        results.sort(key=lambda r: priority.get(r["overall_status"], 4))

        # LLM enrichment: generate plain-language guidance without overriding deterministic states
        from app.core.config import settings as _cfg
        if results and not _cfg.WORKFLOW_FAST_MODE:
            llm_out = invoke_structured_llm(
                schema=EligibilityLLMOutput,
                system_prompt=(
                    "You are the Eligibility Assessment Agent for AGSIS. "
                    "Given deterministic eligibility evaluation results, write a concise 1-sentence plain-language "
                    "summary for each scheme_id in language "
                    f"'{state.get('language', 'en')}'. "
                    "NEVER claim guaranteed approval or override NOT_SATISFIED/UNKNOWN conditions."
                ),
                user_prompt=str([
                    {
                        "scheme_id": r["scheme_id"],
                        "scheme_name": r["scheme_name"],
                        "overall_status": r["overall_status"],
                        "missing_information": r["missing_information"],
                    }
                    for r in results
                ]),
            )
            if llm_out and llm_out.explanations:
                note_map = {e.scheme_id: e.plain_language_note for e in llm_out.explanations}
                for r in results:
                    if r["scheme_id"] in note_map:
                        r["next_steps"].insert(0, note_map[r["scheme_id"]])

        agent_end = datetime.now(timezone.utc)
        exec_ms = int((agent_end - agent_start).total_seconds() * 1000)

        status_summary = {
            "ELIGIBLE": len([r for r in results if r["overall_status"] == "ELIGIBLE"]),
            "POTENTIALLY_ELIGIBLE": len([r for r in results if r["overall_status"] == "POTENTIALLY_ELIGIBLE"]),
            "NOT_ELIGIBLE": len([r for r in results if r["overall_status"] == "NOT_ELIGIBLE"]),
            "INSUFFICIENT_INFO": len([r for r in results if r["overall_status"] == "INSUFFICIENT_INFO"]),
        }

        statuses[-1].update({
            "status": "completed",
            "completed_at": agent_end.isoformat(),
            "output_summary": (
                f"Assessed {len(results)} schemes. "
                f"Eligible: {status_summary['ELIGIBLE']}, "
                f"Potentially: {status_summary['POTENTIALLY_ELIGIBLE']}, "
                f"Not eligible: {status_summary['NOT_ELIGIBLE']}."
            ),
            "execution_time_ms": exec_ms,
        })

        logger.info(f"[EligibilityAssessmentAgent] Completed. {status_summary}")

        return {
            **state,
            "eligibility_results": results,
            "current_agent": "EligibilityAssessmentAgent",
            "agent_statuses": statuses,
        }

    except Exception as e:
        logger.error(f"[EligibilityAssessmentAgent] Error: {e}", exc_info=True)
        statuses[-1].update({
            "status": "error",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        return {
            **state,
            "errors": state.get("errors", []) + [f"EligibilityAssessmentAgent failed: {str(e)}"],
            "agent_statuses": statuses,
            "eligibility_results": [],
        }
