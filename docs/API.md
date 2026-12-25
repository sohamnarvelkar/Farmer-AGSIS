# KrishiSaarthi (Farmer AGSIS) REST API Reference

Base URL: `http://localhost:8000/api`  
Interactive Swagger UI: `http://localhost:8000/api/docs`

## Health
- `GET /api/health` — Service health, environment, `llm_available`, `demo_mode`.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register user, returns JWT bearer token.
- `POST /api/auth/login` — Authenticate with email & password, returns JWT bearer token.
- `POST /api/auth/demo` — Issue JWT for fictional demo evaluator account.
- `POST /api/auth/logout` — Logout acknowledgement.
- `GET /api/auth/me` — Current authenticated user profile.

## Citizen Profile (`/api/profile`)
- `POST /api/profile` — Create profile (requires `consent_given: true`).
- `GET /api/profile` — Retrieve citizen profile.
- `PUT /api/profile` — Update citizen profile & recalculate completion percentage.

## Schemes (`/api/schemes`)
- `GET /api/schemes` — List active DB schemes (`q`, `category`, `jurisdiction`, `state`, `page`, `per_page`) with freshness metadata.
- `GET /api/schemes/{scheme_id}` — Detailed scheme record, eligibility rules, documents, and source freshness.
- `POST /api/schemes/recommend` — Candidate scheme recommendations for profile attributes.

## Multi-Agent Workflow (`/api/workflow`)
- `POST /api/workflow/run` — Execute full 6-agent LangGraph pipeline for user profile.
- `POST /api/workflow/demo` — Execute 6-agent pipeline using sample Maharashtra farmer fixture (`Ramesh Patil`, 3.5 acres).
- `GET /api/workflow/session/{session_id}` — Retrieve workflow session state (owner-only).

## Eligibility (`/api/eligibility`)
- `POST /api/eligibility/assess` — Run deterministic condition-by-condition evaluation.
- `GET /api/eligibility/{assessment_id}` — Retrieve saved eligibility result.

## Document Intelligence & OCR (`/api/documents`)
- `POST /api/documents/analyze` — Upload PDF/JPG/JPEG/PNG, run PyMuPDF/Pillow/Tesseract OCR, delete temp file immediately.
- `GET /api/documents/checklist/{scheme_id}` — Scheme document checklist merged with user's upload/confirmation statuses.
- `GET /api/documents/{document_id}` — Retrieve OCR status & extracted fields (owner-only).
- `POST /api/documents/{document_id}/confirm` — Confirm or edit OCR-extracted fields (owner-only).
- `DELETE /api/documents/{document_id}` — Delete document record (owner-only).

## Application Roadmap (`/api/roadmap`)
- `GET /api/roadmap/{session_id}` — Retrieve generated application roadmaps.
- `PUT /api/roadmap/{roadmap_id}/tasks/{task_id}` — Toggle step completion status.

## Multilingual AI Assistant (`/api/assistant`)
- `POST /api/assistant/chat` — Conversational scheme guidance (`en`, `hi`, `mr`).
- `GET /api/assistant/history` — Session chat history.

## Admin & Knowledge Base (`/api/admin`) — *Requires Admin or Demo Evaluator*
- `GET /api/admin/schemes` — List all schemes with freshness & verification counts.
- `POST /api/admin/schemes` — Add scheme to DB and index into ChromaDB.
- `PUT /api/admin/schemes/{scheme_id}` — Update scheme in DB and re-index.
- `POST /api/admin/schemes/{scheme_id}/verify` — Mark `VERIFIED` and update `last_verified_date`.
- `DELETE /api/admin/schemes/{scheme_id}` — Delete from DB and ChromaDB.
- `POST /api/admin/knowledge-base/upload-pdf` — Extract, clean, chunk, and index official PDF.
- `POST /api/admin/knowledge-base/ingest-url` — Fetch, verify official domain, clean, chunk, and index official URL.
- `POST /api/admin/knowledge-base/ingest` — Rebuild ChromaDB index from DB schemes.
- `POST /api/admin/knowledge-base/query` — Test metadata-filtered semantic RAG query.
- `GET /api/admin/knowledge-base/status` — Vector count & stale scheme metrics.
