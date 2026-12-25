"""
AGSIS - Automated Backend & Multi-Agent Test Suite
Tests authentication, profile normalization, deterministic eligibility engine,
scheme discovery, document processing constraints, and LangGraph workflow.
"""
import pytest
import asyncio
from app.agents.citizen_profiling import normalize_profile, validate_profile, calculate_completion, identify_missing_fields
from app.agents.eligibility_assessment import assess_scheme_eligibility
from app.agents.scheme_discovery import _fallback_scheme_discovery
from app.agents.verification import _is_official_source, _check_source_freshness, verify_scheme_claims
from app.graph.workflow import build_workflow, run_agsis_workflow
from app.services.scheme_seed import SEED_SCHEMES, SCHEME_LOOKUP
from app.graph.state import AGSISWorkflowState


# ─── 1. Citizen Profiling Tests ──────────────────────────────────────────

def test_profile_normalization():
    raw = {
        "state": "Madhya Pradesh",
        "district": "  Bhopal  ",
        "age": "38",
        "occupation": "FARMER",
        "income_range": "1l_1.5l",
        "land_holding_acres": "2.0",
        "land_ownership_type": "Owned",
        "primary_crops": "Wheat, Soybean",
        "is_bpl": "true",
    }
    normalized = normalize_profile(raw)
    assert normalized["state"] == "madhya_pradesh"
    assert normalized["district"] == "bhopal"
    assert normalized["age"] == 38
    assert normalized["occupation"] == "farmer"
    assert normalized["farmer_category"] == "marginal"  # auto-derived for <= 2.47 acres
    assert normalized["land_holding_acres"] == 2.0
    assert normalized["land_ownership_type"] == "owned"
    assert normalized["primary_crops"] == ["wheat", "soybean"]
    assert normalized["is_bpl"] is True
    assert normalized["annual_income"] == 125000.0  # Derived from range


def test_missing_fields_detection():
    incomplete = {"state": "madhya_pradesh"}
    missing = identify_missing_fields(incomplete)
    assert "age" in missing
    assert "occupation" in missing


def test_contradictory_profile_validation():
    contradictory = {
        "land_ownership_type": "landless",
        "land_holding_acres": 3.5,
    }
    errors = validate_profile(contradictory)
    assert any("landless" in e for e in errors)


# ─── 2. Deterministic Eligibility Rules Tests ────────────────────────────

def test_farmer_pm_kisan_eligible():
    pm_kisan = SCHEME_LOOKUP["PM-KISAN"]
    eligible_farmer = {
        "state": "maharashtra",
        "age": 38,
        "occupation": "small_farmer",
        "land_holding_acres": 3.5,
        "land_ownership_type": "owned",
        "additional_context": {
            "Cultivable landholding recorded in state land records (7/12 / Khasra-Khatauni)": True,
            "Aadhaar e-KYC completed and bank account seeded with Aadhaar (DBT enabled)": True,
            "Not an institutional landholder, serving/retired Group A/B/C officer, or Income Tax payer": True,
        },
    }
    res = assess_scheme_eligibility(pm_kisan, eligible_farmer)
    assert res["overall_status"] == "ELIGIBLE"
    land_cond = next(c for c in res["conditions"] if c["condition"] == "Land Holding (Acres)")
    assert land_cond["state"] == "SATISFIED"


def test_caste_category_strict_evaluation():
    birsa_scheme = SCHEME_LOOKUP["MAHA-BIRSA-MUNDA-KRISHI"]
    general_farmer = {
        "state": "maharashtra",
        "age": 35,
        "occupation": "farmer",
        "annual_income": 120000,
        "land_holding_acres": 2.5,
        "land_ownership_type": "owned",
        "caste_category": "GENERAL",
    }
    res_gen = assess_scheme_eligibility(birsa_scheme, general_farmer)
    assert res_gen["overall_status"] == "NOT_ELIGIBLE"
    caste_cond = next(c for c in res_gen["conditions"] if c["condition"] == "Social / Caste Category")
    assert caste_cond["state"] == "NOT_SATISFIED"

    st_farmer = {**general_farmer, "caste_category": "ST"}
    res_st = assess_scheme_eligibility(birsa_scheme, st_farmer)
    assert res_st["overall_status"] in ("ELIGIBLE", "POTENTIALLY_ELIGIBLE")


def test_profile_specific_discovery_excludes_irrelevant():
    punjab_large_farmer = {
        "state": "punjab",
        "age": 48,
        "gender": "male",
        "occupation": "farmer",
        "annual_income": 400000,
        "land_holding_acres": 15.0,  # exceeds PM-KMY 4.94 acre cap & age > 40
        "land_ownership_type": "owned",
        "caste_category": "GENERAL",
        "is_bpl": False,
    }
    cands = _fallback_scheme_discovery(punjab_large_farmer)
    ids = {c["scheme_id"] for c in cands}
    assert "PM-KISAN" in ids
    assert "MAHA-NAMO-SHETKARI" not in ids  # Maharashtra only
    assert "MAHA-BIRSA-MUNDA-KRISHI" not in ids  # Maharashtra ST only
    assert "PM-KMY" not in ids  # Age > 40 and land > 4.94 acres


def test_farmer_land_holding_exceeded():
    pm_kmy = SCHEME_LOOKUP["PM-KMY"]
    large_farmer = {
        "state": "maharashtra",
        "age": 30,
        "occupation": "farmer",
        "land_holding_acres": 10.0,  # Exceeds 2 ha (4.94 acres) threshold
        "land_ownership_type": "owned",
    }
    res = assess_scheme_eligibility(pm_kmy, large_farmer)
    assert res["overall_status"] == "NOT_ELIGIBLE"
    land_cond = next(c for c in res["conditions"] if c["condition"] == "Land Holding (Acres)")
    assert land_cond["state"] == "NOT_SATISFIED"


def test_unknown_condition_handling():
    """Scenario: Missing landholding MUST result in UNKNOWN, not silent assumption of eligibility."""
    pm_kmy = SCHEME_LOOKUP["PM-KMY"]
    missing_land_farmer = {
        "state": "maharashtra",
        "age": 30,
        "occupation": "farmer",
        "land_ownership_type": "owned",
        # land_holding_acres omitted
    }
    res = assess_scheme_eligibility(pm_kmy, missing_land_farmer)
    assert res["overall_status"] == "POTENTIALLY_ELIGIBLE"
    land_cond = next(c for c in res["conditions"] if c["condition"] == "Land Holding (Acres)")
    assert land_cond["state"] == "UNKNOWN"
    assert "Land holding (acres)" in res["missing_information"]


# ─── 3. Scheme Discovery Tests ───────────────────────────────────────────

def test_scheme_discovery_farmer():
    farmer_profile = {
        "occupation": "farmer",
        "state": "maharashtra",
        "land_holding_acres": 3.5,
    }
    candidates = _fallback_scheme_discovery(farmer_profile)
    assert any(c["scheme_id"] in ("PM-KISAN", "MAHA-NAMO-SHETKARI") for c in candidates)


def test_scheme_discovery_tenant_farmer():
    tenant_profile = {
        "occupation": "tenant_farmer",
        "state": "maharashtra",
        "land_ownership_type": "leased_tenant",
        "age": 32,
    }
    candidates = _fallback_scheme_discovery(tenant_profile)
    scheme_ids = [c["scheme_id"] for c in candidates]
    assert "PMFBY" in scheme_ids
    assert "KCC-INTEREST-SUBVENTION" in scheme_ids


# ─── 4. Verification Agent & Quality Control Tests ───────────────────────

def test_official_domain_allowlist():
    assert _is_official_source("https://pmkisan.gov.in") is True
    assert _is_official_source("https://pmfby.gov.in") is True
    assert _is_official_source("https://mahadbt.maharashtra.gov.in/portal") is True
    assert _is_official_source("https://random-blog-about-schemes.com/money") is False
    assert _is_official_source("https://phishing-gov-schemes.xyz") is False


# ─── 5. End-to-End LangGraph Multi-Agent Workflow ────────────────────────

@pytest.mark.asyncio
async def test_full_langgraph_workflow_execution():
    demo_profile = {
        "state": "maharashtra",
        "district": "bhandara",
        "age": 38,
        "gender": "male",
        "occupation": "small_farmer",
        "annual_income": 120000,
        "income_range": "1l_1.5l",
        "land_holding_acres": 3.5,
        "land_ownership_type": "owned",
        "primary_crops": ["rice", "wheat"],
        "irrigation_source": "rainfed",
        "is_bpl": False,
        "caste_category": "OBC",
        "primary_goal": "Find crop insurance, solar pump, and income support for my farm in Maharashtra",
        "consent_given": True,
    }

    final_state = await run_agsis_workflow(
        citizen_profile=demo_profile,
        user_id="test-judge-id",
        language="en",
        is_demo=True,
    )

    # Validate all 6 agents ran and recorded status
    assert final_state["workflow_complete"] is True
    statuses = final_state.get("agent_statuses", [])
    agent_names = [s["agent_name"] for s in statuses]
    assert "CitizenProfilingAgent" in agent_names
    assert "SchemeDiscoveryAgent" in agent_names
    assert "EligibilityAssessmentAgent" in agent_names
    assert "DocumentIntelligenceAgent" in agent_names
    assert "ApplicationGuidanceAgent" in agent_names
    assert "VerificationAgent" in agent_names

    # Check non-empty structured results
    assert len(final_state["candidate_schemes"]) > 0
    assert len(final_state["eligibility_results"]) > 0
    assert len(final_state["application_roadmaps"]) > 0
    assert final_state["verification_result"] is not None
    assert final_state["verification_result"]["verification_status"] in (
        "VERIFIED", "VERIFIED_WITH_WARNINGS"
    )


# ─── 6. Individual Agent Unit Tests ─────────────────────────────────────

def test_individual_agent_1_citizen_profiling():
    from app.agents.citizen_profiling import run_citizen_profiling_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-1",
        "language": "en",
        "citizen_profile": {"state": "Maharashtra", "age": "38", "occupation": "Farmer"},
        "agent_statuses": [],
    }
    out = run_citizen_profiling_agent(state)
    assert out["profile_complete"] is True
    assert out["citizen_profile"]["state"] == "maharashtra"
    assert out["agent_statuses"][-1]["agent_name"] == "CitizenProfilingAgent"
    assert out["agent_statuses"][-1]["status"] == "completed"


def test_individual_agent_2_scheme_discovery():
    from app.agents.scheme_discovery import run_scheme_discovery_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-2",
        "language": "en",
        "citizen_profile": {"state": "maharashtra", "occupation": "farmer", "land_holding_acres": 3.5, "primary_goal": "crop insurance and solar pump"},
        "agent_statuses": [],
    }
    out = run_scheme_discovery_agent(state)
    assert len(out["candidate_schemes"]) > 0
    assert out["agent_statuses"][-1]["agent_name"] == "SchemeDiscoveryAgent"
    assert out["agent_statuses"][-1]["status"] == "completed"


def test_individual_agent_3_eligibility_assessment():
    from app.agents.eligibility_assessment import run_eligibility_assessment_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-3",
        "language": "en",
        "citizen_profile": {"state": "maharashtra", "age": 38, "occupation": "farmer", "land_holding_acres": 3.5, "land_ownership_type": "owned"},
        "candidate_schemes": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "relevance_score": 0.9, "category": "income_support", "retrieved_evidence": [], "source_references": []}],
        "agent_statuses": [],
    }
    out = run_eligibility_assessment_agent(state)
    assert len(out["eligibility_results"]) == 1
    assert out["eligibility_results"][0]["overall_status"] == "POTENTIALLY_ELIGIBLE"
    assert out["agent_statuses"][-1]["agent_name"] == "EligibilityAssessmentAgent"


def test_individual_agent_4_document_intelligence():
    from app.agents.document_intelligence import run_document_intelligence_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-4",
        "language": "en",
        "candidate_schemes": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "relevance_score": 0.9, "category": "income_support", "retrieved_evidence": [], "source_references": []}],
        "eligibility_results": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "overall_status": "ELIGIBLE", "conditions": [], "missing_information": [], "next_steps": [], "warnings": []}],
        "agent_statuses": [],
        "warnings": [],
    }
    out = run_document_intelligence_agent(state)
    assert len(out["document_requirements"]) == 1
    assert len(out["document_requirements"][0]["required_documents"]) > 0
    assert out["agent_statuses"][-1]["agent_name"] == "DocumentIntelligenceAgent"


def test_individual_agent_5_application_guidance():
    from app.agents.application_guidance import run_application_guidance_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-5",
        "language": "en",
        "citizen_profile": {"state": "maharashtra"},
        "candidate_schemes": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "relevance_score": 0.9, "category": "income_support", "retrieved_evidence": [], "source_references": []}],
        "eligibility_results": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "overall_status": "ELIGIBLE", "conditions": [], "missing_information": [], "next_steps": [], "warnings": []}],
        "agent_statuses": [],
    }
    out = run_application_guidance_agent(state)
    assert len(out["application_roadmaps"]) == 1
    assert out["application_roadmaps"][0]["official_portal"] == "https://pmkisan.gov.in"
    assert out["agent_statuses"][-1]["agent_name"] == "ApplicationGuidanceAgent"


def test_individual_agent_6_verification():
    from app.agents.verification import run_verification_agent
    state: AGSISWorkflowState = {
        "session_id": "unit-test-6",
        "language": "en",
        "candidate_schemes": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "relevance_score": 0.9, "category": "income_support", "retrieved_evidence": [], "source_references": []}],
        "eligibility_results": [{"scheme_id": "PM-KISAN", "scheme_name": "PM-KISAN", "overall_status": "ELIGIBLE", "conditions": [], "missing_information": [], "next_steps": [], "warnings": []}],
        "application_roadmaps": [],
        "agent_statuses": [],
        "warnings": [],
    }
    out = run_verification_agent(state)
    assert out["workflow_complete"] is True
    assert out["verification_result"]["final_response_approved"] is True
    assert out["agent_statuses"][-1]["agent_name"] == "VerificationAgent"


def test_conditional_routing_missing_required_fields():
    from app.graph.workflow import route_after_profiling
    incomplete_state: AGSISWorkflowState = {
        "missing_fields": ["age", "occupation"],
        "follow_up_count": 0,
    }
    assert route_after_profiling(incomplete_state) == "ask_follow_up"

    complete_state: AGSISWorkflowState = {
        "missing_fields": ["district (recommended)"],
        "follow_up_count": 0,
    }
    assert route_after_profiling(complete_state) == "scheme_discovery"


# ─── 7. RAG Pipeline, Chunking & Freshness Tests ─────────────────────────

def test_rag_text_cleaning_and_metadata_extraction():
    from app.rag.ingestor import clean_text, extract_scheme_metadata
    raw = "Government of Maharashtra\x00   \n\n\n  Portal: https://mahadbt.maharashtra.gov.in   Income limit ₹8,00,000."
    cleaned = clean_text(raw)
    assert "\x00" not in cleaned
    assert "\n\n\n" not in cleaned
    meta = extract_scheme_metadata(cleaned, "https://mahadbt.maharashtra.gov.in")
    assert meta["is_official_domain"] is True
    assert "8,00,000" in meta["detected_amounts_raw"]


def test_rag_semantic_retrieval_with_metadata_filter():
    from app.rag.retriever import retrieve_scheme_evidence, generate_evidence_backed_answer
    chunks = retrieve_scheme_evidence(
        query="direct income support for farmers in Maharashtra",
        state="maharashtra",
        category="income_support",
        top_k=4,
    )
    assert len(chunks) > 0
    assert all(c["category"] == "income_support" for c in chunks)
    assert all("source_url" in c and "is_fresh" in c for c in chunks)

    answer = generate_evidence_backed_answer(
        query="What is the annual benefit under Namo Shetkari or PM-KISAN?",
        retrieved_chunks=chunks,
        language="en",
    )
    assert answer["grounded"] is True
    assert len(answer["citations"]) > 0
    assert answer["answer"]


def test_rag_unsupported_query_empty_chunks():
    from app.rag.retriever import generate_evidence_backed_answer
    res = generate_evidence_backed_answer("nonexistent scheme", [], language="en")
    assert res["grounded"] is False
    assert len(res["warnings"]) > 0


def test_rag_autonomous_external_scheme_extraction():
    from app.rag.ingestor import autonomously_extract_scheme_info
    sample_html_text = (
        "Maharashtra Post Matric Scholarship for OBC Students. "
        "Eligible applicants must be resident of Maharashtra with annual family income up to Rs. 1,50,000. "
        "Benefits include 100% tuition fee waiver and maintenance allowance. "
        "Required documents: Aadhaar Card, Income Certificate, Domicile Certificate, Caste Certificate, Bank Passbook. "
        "Apply online at https://mahadbt.maharashtra.gov.in"
    )
    info = autonomously_extract_scheme_info(
        sample_html_text,
        source_url="https://mahadbt.maharashtra.gov.in/SchemeData",
        title="Maharashtra Post Matric Scholarship",
    )
    assert info["is_official_domain"] is True
    assert info["category"] == "education"
    assert info["jurisdiction"] == "state"
    assert info["applicable_state"] == "maharashtra"
    assert "tuition fee waiver" in info["benefits"].lower()
    doc_names = [d["document_name"] for d in info["required_documents"]]
    assert "Aadhaar Card" in doc_names
    assert "Income Certificate" in doc_names
    assert "Domicile Certificate" in doc_names

    from app.rag.ingestor import _HTMLTextExtractor
    parser = _HTMLTextExtractor(base_url="https://mahadbt.maharashtra.gov.in/")
    parser.feed('<html><body><a href="/guidelines.pdf">Official Guidelines</a></body></html>')
    assert len(parser.links) == 1
    assert parser.links[0]["url"] == "https://mahadbt.maharashtra.gov.in/guidelines.pdf"
    assert parser.links[0]["is_official"] is True
    assert parser.links[0]["is_pdf"] is True


# ─── 8. Document Intelligence & OCR Tests ────────────────────────────────

@pytest.mark.asyncio
async def test_ocr_real_pdf_extraction(tmp_path):
    import fitz
    from app.ocr.processor import process_document

    pdf_path = tmp_path / "income_cert.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "GOVERNMENT OF MAHARASHTRA\n"
        "Tehsildar Haveli, Pune\n"
        "Name: Priya Deshmukh\n"
        "Annual Family Income: Rs. 1,50,000\n",
    )
    doc.save(str(pdf_path))
    doc.close()

    res = await process_document(str(pdf_path), ".pdf", document_type="Income Certificate")
    assert res["status"] == "text_extracted"
    assert res["confidence"] == 95.0
    assert res["extracted_fields"].get("income_extracted") == 150000
    assert res["extracted_fields"].get("state_detected") == "Maharashtra"
    assert res["extracted_fields"].get("issuing_authority_detected") == "Tehsildar"


@pytest.mark.asyncio
async def test_ocr_clear_png_image(tmp_path):
    from PIL import Image, ImageDraw, ImageFont
    from app.ocr.processor import process_document

    img_path = tmp_path / "clear_cert.png"
    img = Image.new("RGB", (900, 300), color="white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=28)
    draw.text((30, 40), "Name: Priya Deshmukh", fill="black", font=font)
    draw.text((30, 100), "Annual Income: 150000", fill="black", font=font)
    draw.text((30, 160), "State: Maharashtra", fill="black", font=font)
    img.save(str(img_path))

    res = await process_document(str(img_path), ".png", document_type="Income Certificate")
    assert res["status"] == "text_extracted"
    assert "Priya" in res["extracted_text"] or "Maharashtra" in res["extracted_text"]
    assert res["confidence"] is not None and res["confidence"] >= 60


@pytest.mark.asyncio
async def test_ocr_low_quality_blurry_image(tmp_path):
    from PIL import Image, ImageDraw, ImageFilter
    from app.ocr.processor import process_document

    img_path = tmp_path / "blurry.png"
    img = Image.new("RGB", (120, 40), color="gray")
    draw = ImageDraw.Draw(img)
    draw.text((5, 10), "blurred text", fill="darkgray")
    img = img.filter(ImageFilter.GaussianBlur(radius=4))
    img.save(str(img_path))

    res = await process_document(str(img_path), ".png", document_type="Income Certificate")
    assert res["needs_clearer_upload"] is True
    assert len(res["warnings"]) > 0


@pytest.mark.asyncio
async def test_ocr_corrupted_jpg_rejected(tmp_path):
    from app.ocr.processor import process_document

    bad_jpg = tmp_path / "corrupted.jpg"
    bad_jpg.write_bytes(b"not-a-valid-jpeg-file")

    res = await process_document(str(bad_jpg), ".jpg")
    assert res["status"] == "extraction_failed"
    assert res["needs_clearer_upload"] is True


# ─── 9. API Auth, Authorization, Consent & Multilingual Tests ────────────

def test_api_unauthenticated_and_admin_authorization():
    import uuid
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        # 1. Unauthenticated access to protected route -> 401
        r_unauth = client.get("/api/profile")
        assert r_unauth.status_code == 401

        # 2. Register a regular (non-admin) user
        email = f"audit_{uuid.uuid4().hex[:8]}@example.com"
        r_reg = client.post("/api/auth/register", json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Audit Citizen",
        })
        assert r_reg.status_code == 201
        token = r_reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Profile without consent -> 400
        r_no_consent = client.post("/api/profile", headers=headers, json={
            "state": "maharashtra",
            "age": 22,
            "occupation": "student",
            "consent_given": False,
        })
        assert r_no_consent.status_code == 400

        # 4. Non-admin & demo accessing admin login or admin endpoint -> 403 Forbidden
        r_admin = client.get("/api/admin/schemes", headers=headers)
        assert r_admin.status_code == 403
        r_non_admin_login = client.post("/api/auth/admin/login", json={
            "email": email,
            "password": "StrongPassword123!",
        })
        assert r_non_admin_login.status_code == 403

        r_demo = client.post("/api/auth/demo", json={"role": "citizen"})
        assert r_demo.status_code == 200
        assert r_demo.json()["is_demo"] is True
        assert r_demo.json()["is_admin"] is False
        demo_headers = {"Authorization": f"Bearer {r_demo.json()['access_token']}"}
        assert client.get("/api/admin/schemes", headers=demo_headers).status_code == 403
        assert client.get("/api/profile", headers=demo_headers).status_code == 200

        # 4c. Admin Demo: analytics + KB/RAG work, destructive scheme deletion -> 403
        r_demo_admin = client.post("/api/auth/demo", json={"role": "admin"})
        assert r_demo_admin.status_code == 200
        assert r_demo_admin.json()["is_admin"] is True
        assert r_demo_admin.json()["is_demo"] is True
        demo_admin_headers = {"Authorization": f"Bearer {r_demo_admin.json()['access_token']}"}
        r_demo_analytics = client.get("/api/admin/analytics", headers=demo_admin_headers)
        assert r_demo_analytics.status_code == 200
        assert any(u.get("profile") is not None for u in r_demo_analytics.json()["recent_users"])
        assert client.get("/api/admin/schemes", headers=demo_admin_headers).status_code == 200
        assert client.delete("/api/admin/schemes/NONEXISTENT", headers=demo_admin_headers).status_code == 403
        assert client.post("/api/admin/knowledge-base/ingest", headers=demo_admin_headers, json={}).status_code == 200
        r_rag = client.post("/api/admin/knowledge-base/query", headers=demo_admin_headers, json={
            "query": "scholarship for undergraduate student in Maharashtra",
            "state": "maharashtra",
            "top_k": 3,
        })
        assert r_rag.status_code == 200
        assert len(r_rag.json()["retrieved_chunks"]) > 0

        # 4b. Admin login succeeds and grants both admin portal + full user actions
        from app.core.config import settings
        r_admin_login = client.post("/api/auth/admin/login", json={
            "email": settings.ADMIN_EMAIL,
            "password": settings.ADMIN_PASSWORD,
        })
        assert r_admin_login.status_code == 200
        assert r_admin_login.json()["is_admin"] is True
        admin_headers = {"Authorization": f"Bearer {r_admin_login.json()['access_token']}"}
        assert client.get("/api/admin/schemes", headers=admin_headers).status_code == 200

        # Admin cannot log in on citizen login endpoint; new admin can register via /admin/register
        assert client.post("/api/auth/login", json={
            "email": settings.ADMIN_EMAIL,
            "password": settings.ADMIN_PASSWORD,
        }).status_code == 403
        new_admin_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
        r_admin_reg = client.post("/api/auth/admin/register", json={
            "email": new_admin_email,
            "password": "AdminPassword123!",
            "full_name": "New Admin",
        })
        assert r_admin_reg.status_code == 201
        assert r_admin_reg.json()["is_admin"] is True
        assert client.get("/api/profile", headers=admin_headers).status_code in (200, 404)
        assert client.post("/api/assistant/chat", headers=admin_headers, json={
            "message": "scholarship",
            "language": "en",
        }).status_code == 200

        r_analytics = client.get("/api/admin/analytics", headers=admin_headers)
        assert r_analytics.status_code == 200
        analytics_data = r_analytics.json()
        assert analytics_data["summary"]["total_users"] >= 1
        assert analytics_data["summary"]["total_actions"] >= 1
        assert len(analytics_data["recent_actions"]) >= 1
        assert len(analytics_data["recent_users"]) >= 1

        # 5. Multilingual & autonomous agentic assistant (en / hi / mr)
        for lang in ("en", "hi", "mr"):
            r_chat = client.post("/api/assistant/chat", headers=headers, json={
                "message": "Tell me about PM-KISAN and crop insurance PMFBY schemes for a 38 year old farmer with 3 acres in Maharashtra",
                "language": lang,
            })
            assert r_chat.status_code == 200
            data = r_chat.json()
            assert data["language"] == lang
            assert len(data["response"]) > 20
            assert len(data["suggested_schemes"]) > 0
            assert len(data["sources"]) > 0
            assert "eligibility_status" in data["suggested_schemes"][0]
            if lang in ("hi", "mr"):
                assert any("\u0900" <= ch <= "\u097f" for ch in data["response"])
                assert any("\u0900" <= ch <= "\u097f" for ch in data["disclaimer"])


@pytest.mark.asyncio
async def test_workflow_multilingual_hi_mr():
    profile = {
        "state": "maharashtra",
        "district": "Bhandara",
        "age": 38,
        "gender": "male",
        "caste_category": "OBC",
        "occupation": "farmer",
        "land_holding_acres": 3.5,
        "land_ownership_type": "owned",
        "annual_income": 120000,
        "consent_given": True,
    }
    for lang in ("hi", "mr"):
        res = await run_agsis_workflow(
            citizen_profile=profile,
            user_id="test-user",
            language=lang,
            is_demo=False,
        )
        assert len(res["eligibility_results"]) > 0
        first_elig = res["eligibility_results"][0]
        assert len(first_elig["conditions"]) > 0
        assert any("\u0900" <= ch <= "\u097f" for ch in first_elig["conditions"][0]["explanation"])
        assert len(first_elig["next_steps"]) > 0
        assert any("\u0900" <= ch <= "\u097f" for ch in first_elig["next_steps"][-1])
        assert any("\u0900" <= ch <= "\u097f" for ch in res["final_response"])
