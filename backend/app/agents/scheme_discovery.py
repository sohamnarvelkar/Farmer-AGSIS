"""
AGSIS - Agent 2: Scheme Discovery Agent
Performs hybrid retrieval (metadata filter + semantic search) from ChromaDB.
"""
import logging
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from langsmith import traceable

from app.graph.state import AGSISWorkflowState, CandidateScheme
from app.core.config import settings
from app.core.llm import invoke_structured_llm, redact_profile_for_logging

logger = logging.getLogger("agsis.agents.discovery")


class SchemeRelevanceItem(BaseModel):
    scheme_id: str
    relevance_reason: str


class DiscoveryLLMOutput(BaseModel):
    """Structured LLM output for Scheme Discovery Agent."""
    ranked_reasons: List[SchemeRelevanceItem] = Field(default_factory=list)


def _build_metadata_filter(profile: dict) -> dict:
    """Build ChromaDB metadata filter from citizen profile."""
    conditions = []

    # State filter: include central schemes + state-specific ones
    state = profile.get("state")
    if state:
        conditions.append({
            "$or": [
                {"jurisdiction": {"$eq": "central"}},
                {"applicable_state": {"$eq": state}},
                {"applicable_state": {"$eq": "all"}},
            ]
        })

    # Occupation-based category hints
    occupation = profile.get("occupation", "farmer")
    category_map = {
        "farmer": ["income_support", "crop_insurance", "credit_subsidy", "irrigation", "solar_energy", "mechanization", "soil_inputs", "pension_security"],
        "marginal_farmer": ["income_support", "pension_security", "irrigation", "crop_insurance", "credit_subsidy"],
        "small_farmer": ["income_support", "pension_security", "irrigation", "crop_insurance", "credit_subsidy"],
        "tenant_farmer": ["crop_insurance", "credit_subsidy", "irrigation", "soil_inputs"],
        "dairy_livestock_farmer": ["credit_subsidy", "horticulture_livestock"],
        "fisheries_farmer": ["credit_subsidy", "horticulture_livestock"],
        "horticulture_farmer": ["irrigation", "crop_insurance", "mechanization", "soil_inputs"],
        "fpo_member": ["mechanization", "soil_inputs", "market_storage"],
    }
    # (category filter is advisory, not mandatory – we don't restrict discovery)

    if conditions:
        return {"$and": conditions} if len(conditions) > 1 else conditions[0]
    return {}


def _build_discovery_query(profile: dict) -> str:
    """Build natural language query for semantic search."""
    parts = []

    goal = profile.get("primary_goal", "")
    if goal:
        parts.append(goal)

    occupation = profile.get("occupation", "farmer")
    if occupation:
        parts.append(f"{occupation.replace('_', ' ')} agricultural schemes")

    state = profile.get("state", "")
    if state:
        parts.append(f"{state.replace('_', ' ')} farmer schemes")

    if profile.get("land_holding_acres") is not None:
        parts.append(f"{profile['land_holding_acres']} acres farm land")

    if profile.get("primary_crops"):
        crops = profile["primary_crops"]
        if isinstance(crops, list):
            parts.append("crops " + " ".join(crops[:4]))

    if profile.get("irrigation_source"):
        parts.append(f"{profile['irrigation_source']} irrigation")

    income = profile.get("annual_income")
    if income is not None and income < 150000:
        parts.append("small marginal farmer subsidy financial assistance")

    if profile.get("is_bpl"):
        parts.append("BPL below poverty line farmer scheme")

    if not parts:
        parts.append("Indian government farmer agricultural welfare scheme subsidy")

    return " | ".join(parts)


def _is_profile_compatible(scheme: dict, profile: dict) -> bool:
    """
    Filter out schemes that are strictly incompatible with known citizen profile attributes.
    If a profile attribute is missing/unknown, do NOT exclude the scheme (leave it for EligibilityAgent to mark UNKNOWN).
    """
    rules = scheme.get("eligibility_rules", {})

    # 1. State compatibility
    profile_state = (profile.get("state") or "").lower().replace(" ", "_")
    req_state = (rules.get("state") or scheme.get("applicable_state") or "").lower().replace(" ", "_")
    if profile_state and req_state and req_state not in ("all", "central", "") and req_state != profile_state:
        return False

    # 2. Occupation compatibility
    profile_occ = (profile.get("occupation") or "").lower()
    req_occs = [o.lower() for o in (rules.get("occupations") or [])]
    if profile_occ and req_occs and profile_occ not in req_occs:
        return False

    # 3. Gender compatibility
    profile_gender = (profile.get("gender") or "").lower()
    req_gender = (rules.get("gender") or "").lower()
    if profile_gender and req_gender and profile_gender != req_gender:
        return False

    # 4. Caste category compatibility
    profile_caste = (profile.get("caste_category") or "").upper()
    req_castes = [c.upper() for c in (rules.get("caste_categories") or [])]
    if profile_caste and req_castes and profile_caste not in req_castes:
        return False

    # 5. Age bounds compatibility (exclude clearly out-of-range schemes from recommendations)
    age = profile.get("age")
    if age is not None:
        min_age = rules.get("min_age")
        max_age = rules.get("max_age")
        if min_age is not None and age < min_age:
            return False
        if max_age is not None and age > max_age:
            return False

    # 6. BPL compatibility
    is_bpl = profile.get("is_bpl")
    if is_bpl is False and rules.get("requires_bpl"):
        return False

    # 7. Land holding compatibility (exclude strictly out-of-range landholdings)
    land_acres = profile.get("land_holding_acres")
    if land_acres is not None:
        min_land = rules.get("min_land_acres")
        max_land = rules.get("max_land_acres")
        if min_land is not None and land_acres < min_land:
            return False
        if max_land is not None and land_acres > max_land:
            return False

    # 8. Land ownership type compatibility
    ownership = (profile.get("land_ownership_type") or "").lower()
    req_ownership = [o.lower() for o in (rules.get("land_ownership_types") or [])]
    if ownership and req_ownership and ownership not in req_ownership:
        return False

    return True


def _filter_and_rank_candidates(candidates: List[CandidateScheme], profile: dict) -> List[CandidateScheme]:
    """Filter ChromaDB candidates by strict profile compatibility and supplement with exact profile matches."""
    from app.services.scheme_seed import SCHEME_LOOKUP

    compatible_map = {}
    for c in candidates:
        scheme = SCHEME_LOOKUP.get(c["scheme_id"])
        if scheme and not _is_profile_compatible(scheme, profile):
            continue
        compatible_map[c["scheme_id"]] = c

    # Ensure any strong profile-matched schemes from seed are included even if semantic distance ranked them lower
    for fc in _fallback_scheme_discovery(profile):
        if fc["scheme_id"] not in compatible_map:
            compatible_map[fc["scheme_id"]] = fc
        else:
            # Blend semantic score with deterministic profile score
            existing = compatible_map[fc["scheme_id"]]
            existing["relevance_score"] = round(min(1.0, (existing["relevance_score"] + fc["relevance_score"]) / 2 + 0.1), 3)

    ranked = list(compatible_map.values())
    ranked.sort(key=lambda x: x["relevance_score"], reverse=True)
    return ranked[:8]


def _fallback_scheme_discovery(profile: dict) -> List[CandidateScheme]:
    """
    Deterministic profile-based discovery across the verified scheme dataset.
    """
    from app.services.scheme_seed import SEED_SCHEMES

    occupation = profile.get("occupation", "")
    state = profile.get("state", "")
    income = profile.get("annual_income")
    edu = profile.get("education_level", "")
    gender = profile.get("gender", "")
    is_bpl = profile.get("is_bpl", False)
    caste = (profile.get("caste_category") or "").upper()

    results = []
    for scheme in SEED_SCHEMES:
        if not _is_profile_compatible(scheme, profile):
            continue

        score = 0.0
        evidence = []

        # Occupation / target match
        targets = scheme.get("target_beneficiaries", [])
        rules = scheme.get("eligibility_rules", {})
        if occupation and (occupation in (rules.get("occupations") or []) or any(occupation in t.lower() for t in targets)):
            score += 0.4
            evidence.append(f"Matches occupation: {occupation}")

        # State match
        s_state = scheme.get("applicable_state", "")
        if state and s_state and state in s_state.lower():
            score += 0.25
            evidence.append(f"State-specific scheme for {state.replace('_', ' ').title()}")
        elif s_state in ("", "all", "central"):
            score += 0.15
            evidence.append("Applicable across India / Maharashtra")

        # Income match
        max_income = rules.get("max_annual_income")
        if max_income and income is not None:
            if income <= max_income:
                score += 0.2
                evidence.append(f"Income within limit (≤ ₹{max_income:,.0f})")
        elif max_income is None:
            score += 0.05

        # Caste match
        req_castes = [c.upper() for c in (rules.get("caste_categories") or [])]
        if caste and req_castes and caste in req_castes:
            score += 0.2
            evidence.append(f"Matches category: {caste}")

        # Education match
        min_edu = rules.get("min_education")
        edu_order = [
            "no_formal", "primary", "secondary", "higher_secondary",
            "undergraduate", "postgraduate", "doctorate", "vocational"
        ]
        if min_edu and edu:
            if edu_order.index(edu) >= edu_order.index(min_edu) if edu in edu_order and min_edu in edu_order else True:
                score += 0.1
                evidence.append("Education requirement met")

        # BPL
        if is_bpl and rules.get("requires_bpl"):
            score += 0.2
            evidence.append("BPL status matches requirement")

        # Gender
        required_gender = rules.get("gender")
        if required_gender and gender and required_gender.lower() == gender.lower():
            score += 0.15
            evidence.append(f"Gender requirement matches ({required_gender})")

        if score > 0.1:
            results.append({
                "scheme_id": scheme["id"],
                "scheme_name": scheme["scheme_name"],
                "relevance_score": min(round(score, 3), 1.0),
                "category": scheme.get("category", "other"),
                "retrieved_evidence": evidence,
                "source_references": [scheme.get("official_source_url", "")],
            })

    # Sort by relevance score
    results.sort(key=lambda x: x["relevance_score"], reverse=True)
    return results[:8]


def _chroma_discovery(profile: dict, top_k: int = 12) -> List[CandidateScheme]:
    """Perform semantic + metadata retrieval from ChromaDB."""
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

        query_text = _build_discovery_query(profile)
        where_filter = _build_metadata_filter(profile)

        kwargs = {
            "query_texts": [query_text],
            "n_results": min(top_k, count),
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            kwargs["where"] = where_filter

        results = collection.query(**kwargs)

        by_scheme = {}
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc, meta, dist in zip(docs, metas, distances):
            # Convert distance to relevance score (L2/cosine distance)
            relevance = max(0.0, 1.0 - (dist / 2.0))
            if relevance < 0.15:
                continue
            sid = meta.get("scheme_id", "")
            if not sid:
                continue
            if sid not in by_scheme:
                by_scheme[sid] = {
                    "scheme_id": sid,
                    "scheme_name": meta.get("scheme_name", "Unknown"),
                    "relevance_score": round(relevance, 3),
                    "category": meta.get("category", "other"),
                    "retrieved_evidence": [doc[:300]],
                    "source_references": [meta.get("source_url", "")],
                }
            else:
                existing = by_scheme[sid]
                if relevance > existing["relevance_score"]:
                    existing["relevance_score"] = round(relevance, 3)
                if len(existing["retrieved_evidence"]) < 3:
                    existing["retrieved_evidence"].append(doc[:300])

        candidates = list(by_scheme.values())
        candidates.sort(key=lambda x: x["relevance_score"], reverse=True)
        return candidates[:8]

    except Exception as e:
        logger.warning(f"[SchemeDiscoveryAgent] ChromaDB unavailable: {e}. Using fallback.")
        return []


@traceable(name="SchemeDiscoveryAgent", run_type="chain")
def run_scheme_discovery_agent(state: AGSISWorkflowState) -> AGSISWorkflowState:
    """
    Agent 2: Scheme Discovery Agent
    Discovers relevant schemes using hybrid retrieval.
    """
    agent_start = datetime.now(timezone.utc)
    logger.info(f"[SchemeDiscoveryAgent] Starting for session {state.get('session_id')}")

    statuses = list(state.get("agent_statuses", []))
    statuses.append({
        "agent_name": "SchemeDiscoveryAgent",
        "status": "running",
        "started_at": agent_start.isoformat(),
        "completed_at": None,
        "output_summary": None,
        "execution_time_ms": None,
        "error": None,
    })

    try:
        profile = state.get("citizen_profile", {})
        query = _build_discovery_query(profile)

        # Try ChromaDB first, then strictly filter & rank by citizen profile
        candidates = _chroma_discovery(profile)
        candidates = _filter_and_rank_candidates(candidates, profile)
        logger.info(f"[SchemeDiscoveryAgent] Profile-filtered discovery found {len(candidates)} compatible schemes.")

        # LLM enrichment: attach concise relevance reasons strictly for retrieved schemes
        from app.core.config import settings as _cfg
        if candidates and not _cfg.WORKFLOW_FAST_MODE:
            llm_out = invoke_structured_llm(
                schema=DiscoveryLLMOutput,
                system_prompt=(
                    "You are the Scheme Discovery Agent for AGSIS. "
                    "Given a citizen profile and retrieved schemes from ChromaDB, provide a 1-sentence "
                    "relevance reason for each scheme_id. NEVER invent new scheme_ids."
                ),
                user_prompt=(
                    f"Profile: {redact_profile_for_logging(profile)}\n"
                    f"Retrieved schemes: {[{'scheme_id': c['scheme_id'], 'scheme_name': c['scheme_name'], 'category': c['category']} for c in candidates]}"
                ),
            )
            if llm_out and llm_out.ranked_reasons:
                reason_map = {item.scheme_id: item.relevance_reason for item in llm_out.ranked_reasons}
                for c in candidates:
                    if c["scheme_id"] in reason_map:
                        c["retrieved_evidence"].insert(0, reason_map[c["scheme_id"]])

        agent_end = datetime.now(timezone.utc)
        exec_ms = int((agent_end - agent_start).total_seconds() * 1000)

        statuses[-1].update({
            "status": "completed",
            "completed_at": agent_end.isoformat(),
            "output_summary": f"Discovered {len(candidates)} candidate schemes for profile.",
            "execution_time_ms": exec_ms,
        })

        return {
            **state,
            "candidate_schemes": candidates,
            "discovery_query": query,
            "total_schemes_searched": len(candidates),
            "current_agent": "SchemeDiscoveryAgent",
            "agent_statuses": statuses,
        }

    except Exception as e:
        logger.error(f"[SchemeDiscoveryAgent] Error: {e}", exc_info=True)
        statuses[-1].update({
            "status": "error",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
        return {
            **state,
            "errors": state.get("errors", []) + [f"SchemeDiscoveryAgent failed: {str(e)}"],
            "agent_statuses": statuses,
            "candidate_schemes": state.get("candidate_schemes", []),
        }
