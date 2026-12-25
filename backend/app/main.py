"""
AGSIS - FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import logger
from app.database.session import init_db
from app.api import auth, profile, schemes, workflow, documents, assistant, admin, eligibility, roadmap

# ─── Lifespan ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER} | Model: {settings.LLM_MODEL}")
    logger.info(f"LLM Available: {settings.llm_available}")
    logger.info(f"LangSmith Tracing: {settings.LANGSMITH_TRACING}")
    logger.info(f"Demo Mode: {settings.DEMO_MODE_ENABLED}")

    # Initialize database and seed verified schemes
    await init_db()
    from sqlalchemy import select
    from app.database.session import AsyncSessionLocal
    from app.services.scheme_service import ensure_schemes_seeded
    from app.models.models import User
    from app.core.security import hash_password

    async with AsyncSessionLocal() as db:
        seeded = await ensure_schemes_seeded(db)
        if seeded:
            logger.info(f"Seeded {seeded} verified schemes into database")

        # Ensure default admin user exists
        res_admin = await db.execute(select(User).where(User.email == settings.ADMIN_EMAIL.strip().lower()))
        admin_user = res_admin.scalar_one_or_none()
        if not admin_user:
            admin_user = User(
                email=settings.ADMIN_EMAIL.strip().lower(),
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                full_name=settings.ADMIN_FULL_NAME,
                is_admin=True,
                is_active=True,
            )
            db.add(admin_user)
            await db.commit()
            logger.info(f"Seeded default admin account: {settings.ADMIN_EMAIL}")
        elif not admin_user.is_admin:
            admin_user.is_admin = True
            await db.commit()
    logger.info("Database initialized")

    # Create temp upload directory
    import os
    os.makedirs(settings.TEMP_UPLOAD_DIR, exist_ok=True)

    yield

    logger.info("AGSIS shutting down")


# ─── App ─────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="KrishiSaarthi (Farmer AGSIS) - Agricultural Scheme Intelligence System",
    description=(
        "AI-powered agricultural platform helping Indian farmers discover crop insurance, income support, "
        "KCC credit, solar pumps, micro-irrigation, and farm mechanization subsidies, assess indicative "
        "eligibility, and prepare land/crop documents. "
        "\n\n**DISCLAIMER**: KrishiSaarthi provides AI-assisted guidance only. "
        "Final eligibility and benefit approval rests with the government agriculture authority."
    ),
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def activity_tracking_middleware(request: Request, call_next):
    import time
    from app.core.activity import classify_action, log_user_activity
    from app.core.security import decode_token

    action = classify_action(request.method, request.url.path)
    start = time.perf_counter()
    response = await call_next(request)

    if action is not None:
        duration_ms = int((time.perf_counter() - start) * 1000)
        user_id = None
        user_email = None
        user_role = "anonymous"
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            try:
                payload = decode_token(auth_header.split(" ", 1)[1].strip())
                user_id = payload.get("sub")
                user_email = payload.get("email")
                if payload.get("is_demo") and payload.get("is_admin"):
                    user_role = "demo_admin"
                elif payload.get("is_admin"):
                    user_role = "admin"
                elif payload.get("is_demo") or user_email == settings.DEMO_USER_EMAIL:
                    user_role = "demo"
                else:
                    user_role = "citizen"
            except Exception:
                pass
        await log_user_activity(
            action=action,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            user_id=user_id,
            user_email=user_email,
            user_role=user_role,
            duration_ms=duration_ms,
        )
    return response

# ─── Global Exception Handler ────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    detail = (
        f"Internal server error: {type(exc).__name__}: {str(exc)}"
        if settings.DEBUG
        else "An internal error occurred. Please try again."
    )
    return JSONResponse(
        status_code=500,
        content={"detail": detail},
    )

# ─── Routers ─────────────────────────────────────────────────────────────────

app.include_router(auth.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(schemes.router, prefix="/api")
app.include_router(workflow.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(eligibility.router, prefix="/api")
app.include_router(roadmap.router, prefix="/api")

# ─── Health Check ────────────────────────────────────────────────────────────

@app.get("/api/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "llm_available": settings.llm_available,
        "demo_mode": settings.DEMO_MODE_ENABLED,
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "AGSIS API is running",
        "docs": "/api/docs",
        "health": "/api/health",
    }
