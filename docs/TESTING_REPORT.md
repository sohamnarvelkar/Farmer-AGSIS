# KrishiSaarthi (Farmer AGSIS) Technical Audit & Testing Report

## 1. Automated Test Execution Summary
- **Backend Test Suite (`pytest tests/test_all.py -v`)**: **29/29 tests passed**
  - Farmer Profiling: normalization (landholding acres, auto-derived `farmer_category`, crops), missing field detection, contradictory input validation, individual agent execution.
  - Scheme Discovery: farmer & tenant farmer discovery, ChromaDB vector retrieval, individual agent execution.
  - Eligibility Engine: deterministic PM-KISAN & landholding (acres) pass/fail, missing landholding -> `UNKNOWN` (never assumed `SATISFIED`), strict caste category checks, individual agent execution.
  - Document Intelligence & OCR: real PyMuPDF PDF extraction (`95.0%` confidence), real Pillow + Tesseract clear PNG extraction (`>= 60%`), low-quality blurry PNG flagging (`needs_clearer_upload=True`), corrupted JPG rejection, 7/12 & Khasra field extraction.
  - Application Guidance & Verification: official `.gov.in`/`.nic.in`/`pmkisan.gov.in`/`pmfby.gov.in`/`mahadbt.maharashtra.gov.in` allowlist enforcement, non-official domain rejection, individual agent execution.
  - LangGraph Orchestration: conditional routing (`ask_follow_up` vs `scheme_discovery`), end-to-end 6-agent workflow execution.
  - RAG Pipeline: text cleaning, metadata extraction, metadata-filtered ChromaDB retrieval (`agsis_schemes`, 70 chunks across 12 Central/State agricultural schemes), empty/unsupported query handling.
  - Security & Multilingual API: `401` on unauthenticated protected routes, `400` on missing consent, `403` on non-admin access to `/api/admin/schemes`, `200` on `en`/`hi`/`mr` farmer assistant chat.
- **Frontend Build (`npm run build`)**: Passed TypeScript compilation (`tsc`) and Vite production bundling.
- **Live E2E Journey**: Verified registration, profile creation, scheme filtering, scheme detail retrieval, 6-agent workflow execution, document checklist retrieval, roadmap task completion toggle, Marathi assistant chat, and Vite `/api` proxy to FastAPI.

## 2. Honest Assessment of Current Limitations & Incomplete Items
1. **External LLM & LangSmith Connectivity**:
   - All 6 agents and the AI assistant integrate with the configured LLM (`gemini-3.8-flash`) and LangSmith `@traceable` tracing. When outbound network access is blocked or Google's API returns `503 UNAVAILABLE`, agents gracefully fall back to deterministic responses so the workflow remains functional.
   - Live LangSmith trace upload was verified when outbound HTTPS was permitted (`RUN_NAMES` including `VerificationAgent`, `ApplicationGuidanceAgent`, `ChatGoogleGenerativeAI`), though `list_runs` deprecation warnings appear in `langsmith 0.16.3`.
2. **Tesseract Language Packs on Host**:
   - Windows Tesseract installation (`C:\Program Files\Tesseract-OCR\tesseract.exe`) currently has `eng` and `osd` traineddata installed; `hin` and `mar` OCR packs are not installed locally, so `processor.py` automatically falls back to `eng` for image OCR (while Docker Linux image installs `tesseract-ocr-hin` and `tesseract-ocr-mar`).
3. **In-Memory Session Caches**:
   - `users`, `citizen_profiles`, `schemes`, `scheme_sources`, and `uploaded_documents` persist in SQLAlchemy (SQLite/PostgreSQL). However, `_workflow_sessions` (`api/workflow.py`), `_assessments_store` (`api/eligibility.py`), and `_conversations` (`api/assistant.py`) currently use in-memory dictionaries across server restarts (recommended to move to PostgreSQL/Redis for multi-worker production).
4. **Database Engine in Local Dev vs Production**:
   - Local `.env` defaults to `sqlite+aiosqlite:///./agsis.db` for zero-setup hackathon execution; `docker-compose.yml` and `.env.example` configure PostgreSQL (`postgresql+asyncpg://...`) with `asyncpg` installed.
