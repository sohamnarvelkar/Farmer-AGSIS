"""AGSIS - Real-time user activity tracking helper."""
import logging
from typing import Optional
from app.database.session import AsyncSessionLocal
from app.models.models import UserActivityLog

logger = logging.getLogger("agsis.activity")


def classify_action(method: str, path: str) -> Optional[str]:
    """Map an HTTP method + path to a clean human-readable action name, or None to skip."""
    if path in ("/api/health", "/api/admin/analytics", "/api/docs", "/api/redoc", "/api/openapi.json"):
        return None
    if path.startswith("/api/auth/admin/register"):
        return "ADMIN_REGISTER"
    if path.startswith("/api/auth/admin/login"):
        return "ADMIN_LOGIN"
    if path.startswith("/api/auth/login"):
        return "USER_LOGIN"
    if path.startswith("/api/auth/register"):
        return "USER_REGISTER"
    if path.startswith("/api/auth/demo"):
        return "DEMO_LOGIN"
    if path.startswith("/api/auth/logout"):
        return "LOGOUT"
    if path.startswith("/api/auth/me"):
        return None
    if path.startswith("/api/profile") and method in ("POST", "PUT"):
        return "PROFILE_SAVED"
    if path.startswith("/api/profile") and method == "GET":
        return "PROFILE_VIEWED"
    if path.startswith("/api/workflow/demo"):
        return "WORKFLOW_DEMO_RUN"
    if path.startswith("/api/workflow/run"):
        return "WORKFLOW_AI_RUN"
    if path.startswith("/api/documents/analyze"):
        return "DOCUMENT_OCR_UPLOAD"
    if "/confirm" in path and path.startswith("/api/documents"):
        return "DOCUMENT_CONFIRMED"
    if path.startswith("/api/documents") and method == "DELETE":
        return "DOCUMENT_DELETED"
    if path.startswith("/api/assistant/chat"):
        return "AI_ASSISTANT_CHAT"
    if path.startswith("/api/roadmap") and method == "PUT":
        return "ROADMAP_STEP_UPDATED"
    if path.startswith("/api/schemes") and method == "GET":
        return "SCHEMES_BROWSED"
    if path.startswith("/api/admin/schemes") and method == "POST":
        return "ADMIN_SCHEME_ACTION"
    if path.startswith("/api/admin/knowledge-base"):
        return "ADMIN_KB_ACTION"
    if path.startswith("/api/"):
        return f"{method}_{path.replace('/api/', '').split('/')[0].upper()}"
    return None


async def log_user_activity(
    action: str,
    method: str,
    path: str,
    status_code: int,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    user_role: str = "citizen",
    duration_ms: Optional[int] = None,
) -> None:
    try:
        async with AsyncSessionLocal() as db:
            entry = UserActivityLog(
                user_id=user_id,
                user_email=user_email,
                user_role=user_role,
                action=action,
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=duration_ms,
            )
            db.add(entry)
            await db.commit()
    except Exception as exc:
        logger.debug(f"Activity log skipped: {exc}")
