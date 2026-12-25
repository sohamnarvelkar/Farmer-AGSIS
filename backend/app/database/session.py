"""
AGSIS - Database session management
"""
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.config import settings
from app.models.models import Base

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_db_url = settings.DATABASE_URL
if _db_url == "sqlite+aiosqlite:///./agsis.db":
    _db_url = f"sqlite+aiosqlite:///{(_BACKEND_DIR / 'agsis.db').as_posix()}"

engine_kwargs = {
    "echo": settings.DEBUG,
}

# SQLite-specific settings for async
if "sqlite" in _db_url:
    engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    engine_kwargs["poolclass"] = StaticPool

engine = create_async_engine(_db_url, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables and safely add new farmer columns on existing SQLite DBs."""
    from sqlalchemy import text

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if "sqlite" in _db_url:
            res = await conn.execute(text("PRAGMA table_info(citizen_profiles)"))
            existing_cols = {row[1] for row in res.fetchall()}
            farmer_cols = {
                "farmer_category": "VARCHAR(50)",
                "land_holding_acres": "FLOAT",
                "land_ownership_type": "VARCHAR(50)",
                "primary_crops": "JSON",
                "irrigation_source": "VARCHAR(50)",
                "livestock_type": "VARCHAR(50)",
                "has_kcc": "BOOLEAN",
                "has_soil_health_card": "BOOLEAN",
                "has_pm_kisan_registration": "BOOLEAN",
                "bank_account_aadhaar_seeded": "BOOLEAN",
            }
            for col_name, col_type in farmer_cols.items():
                if col_name not in existing_cols:
                    await conn.execute(text(f"ALTER TABLE citizen_profiles ADD COLUMN {col_name} {col_type}"))
