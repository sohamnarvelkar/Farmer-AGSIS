"""
AGSIS - Autonomous Government Scheme Intelligence System
Core configuration module
"""
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List, Optional
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "KrishiSaarthi (Farmer AGSIS) - Agricultural Scheme Intelligence System"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./agsis.db"

    # Security
    SECRET_KEY: str = "agsis-dev-secret-change-in-production-32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    # LLM
    LLM_PROVIDER: str = "google"
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gemini-3.8-flash"
    LLM_TIMEOUT_SECONDS: float = 12.0
    WORKFLOW_FAST_MODE: bool = True
    EMBEDDING_MODEL: str = "models/text-embedding-004"
    EMBEDDING_PROVIDER: str = "google"

    # LangSmith
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: Optional[str] = None
    LANGSMITH_PROJECT: str = "agsis-hackathon"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"

    # ChromaDB
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_db"
    CHROMA_COLLECTION_NAME: str = "agsis_schemes"

    # OCR
    OCR_LANGUAGE: str = "eng+hin+mar"
    TESSERACT_CMD: Optional[str] = None
    MAX_UPLOAD_SIZE_MB: int = 10
    TEMP_UPLOAD_DIR: str = "./temp_uploads"
    DOCUMENT_RETENTION_HOURS: int = 24

    # URLs
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"

    # Demo
    DEMO_MODE_ENABLED: bool = True
    DEMO_USER_EMAIL: str = "demo@agsis.gov.in"
    DEMO_USER_PASSWORD: str = "demo123456"
    DEMO_ADMIN_EMAIL: str = "demo-admin@agsis.gov.in"
    DEMO_ADMIN_PASSWORD: str = "DemoAdmin@123"

    # Default Admin
    ADMIN_EMAIL: str = "admin@agsis.gov.in"
    ADMIN_PASSWORD: str = "Admin@123456"
    ADMIN_FULL_NAME: str = "AGSIS Administrator"

    model_config = {"env_file": (".env", "../.env"), "extra": "ignore"}

    @property
    def llm_available(self) -> bool:
        return bool(self.LLM_API_KEY)

    @property
    def chroma_path(self) -> str:
        if os.path.isabs(self.CHROMA_PERSIST_DIRECTORY):
            return self.CHROMA_PERSIST_DIRECTORY
        if os.path.exists(self.CHROMA_PERSIST_DIRECTORY):
            return self.CHROMA_PERSIST_DIRECTORY
        parent_path = os.path.join("..", self.CHROMA_PERSIST_DIRECTORY)
        if os.path.exists(parent_path):
            return parent_path
        return self.CHROMA_PERSIST_DIRECTORY

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


settings = Settings()

# Configure LangSmith if enabled
if settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
