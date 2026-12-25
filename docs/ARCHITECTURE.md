# KrishiSaarthi (Farmer AGSIS) System Architecture

## 1. Overview
**KrishiSaarthi (Farmer AGSIS — Agricultural Scheme Intelligence System)** is a full-stack multi-agent AI platform built to help Indian farmers discover Central and State agricultural schemes (PM-KISAN, Namo Shetkari, PMFBY, KCC, PM-KUSUM, PMKSY, SMAM, Soil Health Card, PM-KMY, PoCRA, Birsa Munda Krishi Kranti, PKVY), evaluate deterministic landholding & category eligibility, review 7/12 & land document readiness, and follow verified application roadmaps.

## 2. Logical Layers
1. **Presentation Layer (`frontend/`)**:
   - React 18, TypeScript, Vite, Tailwind CSS, React Router v6, Axios, Lucide Icons, Recharts.
   - Multilingual UI (`en`, `hi`, `mr`) via `LangContext.tsx`.
   - Protected citizen routes (`/dashboard`, `/profile`, `/workflow`, `/documents`, `/assistant`, `/admin`) + public routes (`/`, `/login`, `/register`, `/schemes`, `/schemes/:id`, `/demo`).
2. **API Layer (`backend/app/api/`)**:
   - FastAPI async REST API with Pydantic v2 validation, JWT Bearer authentication (`python-jose` + `passlib[bcrypt]`), and Swagger/OpenAPI docs (`/api/docs`).
3. **Orchestration Layer (`backend/app/graph/`)**:
   - **LangGraph** stateful `StateGraph` sharing `AGSISWorkflowState` (`TypedDict`).
   - Conditional routing:
     - `route_after_profiling`: loops to `ask_follow_up` if required profile fields (`state`, `age`, `occupation`) are missing (bounded by `MAX_FOLLOW_UPS = 2`), else proceeds to `scheme_discovery`.
     - `route_after_verification`: routes to `END` or `flag_for_review` if verification fails.
4. **Six Specialized Agents (`backend/app/agents/`)**:
   - `CitizenProfilingAgent` (`citizen_profiling.py`): Farmer profile normalization (acres, ownership type, crops, irrigation), contradiction detection, missing field identification, LLM goal/follow-up refinement.
   - `SchemeDiscoveryAgent` (`scheme_discovery.py`): ChromaDB metadata-filtered semantic retrieval + land/ownership compatibility filtering + seed fallback.
   - `EligibilityAssessmentAgent` (`eligibility_assessment.py`): Deterministic Python evaluation (`SATISFIED`, `NOT_SATISFIED`, `UNKNOWN`, `NEEDS_INTERPRETATION`) for landholding (acres), ownership type, age, income, and caste category.
   - `DocumentIntelligenceAgent` (`document_intelligence.py`): Agricultural document checklists (7/12, Khasra-Khatauni, Sowing Certificate) + OCR coordination.
   - `ApplicationGuidanceAgent` (`application_guidance.py`): Ordered preparation steps, KVK/CSC/Taluka Krishi office guidance, official portal links.
   - `VerificationAgent` (`verification.py`): Official agricultural domain allowlist (`pmkisan.gov.in`, `pmfby.gov.in`, `pmkusum.mnre.gov.in`, `mahadbt.maharashtra.gov.in`, `*.gov.in`, `*.nic.in`), 180-day freshness check, unverified benefit/deadline flagging, LLM audit.
5. **RAG & Document Intelligence (`backend/app/rag/`, `backend/app/ocr/`)**:
   - **ChromaDB** persistent vector store (`agsis_schemes` collection) with LangChain `RecursiveCharacterTextSplitter` (`chunk_size=700`, `chunk_overlap=100`).
   - **PyMuPDF + Pillow + Tesseract OCR** pipeline for PDF/JPG/JPEG/PNG extraction, confidence scoring, low-quality detection, and immediate temporary file cleanup.
6. **Data & Observability (`backend/app/models/`, `backend/app/core/llm.py`)**:
   - Async SQLAlchemy 2.0 supporting PostgreSQL (`asyncpg`) and SQLite (`aiosqlite`), with Alembic migrations (`backend/alembic/`).
   - **LangSmith** `@traceable` decorators on the workflow and all 6 agents.
