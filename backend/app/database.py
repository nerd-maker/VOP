"""
Database configuration for VirtualPharma-India.
Provides async engine for FastAPI and sync session for Celery workers.
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import create_engine
from contextlib import contextmanager

from app.config import settings


# ---------------------------------------------------------------------------
# Async engine — used by FastAPI endpoints
# ---------------------------------------------------------------------------
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.ENVIRONMENT == "development",
    pool_size=20,
    max_overflow=10,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ---------------------------------------------------------------------------
# Sync engine — used by Celery workers (Celery does not support async natively)
# ---------------------------------------------------------------------------
_sync_url = settings.DATABASE_URL.replace("+asyncpg", "+psycopg2").replace(
    "postgresql+psycopg2", "postgresql"
)
sync_engine = create_engine(_sync_url, pool_size=5, max_overflow=5)
SyncSessionLocal = sessionmaker(bind=sync_engine)


@contextmanager
def sync_session():
    """Context manager yielding a synchronous DB session for Celery tasks."""
    session = SyncSessionLocal()
    try:
        yield session
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Base class for all ORM models
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Async dependency for FastAPI route injection
# ---------------------------------------------------------------------------
async def get_db():
    """Yield an async database session; auto-closes on request completion."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
