"""
Pytest configuration and shared fixtures for VirtualPharma-India backend tests.
Uses PostgreSQL-backed tests with a dedicated test database.
"""
import os
from typing import AsyncGenerator

import psycopg2
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app
from app.models import (  # noqa: F401
    audit,
    drug,
    drug_version,
    population,
    project,
    simulation,
    simulation_batch,
    simulation_result,
    simulation_run,
    user,
)
from app.models.user import User
from app.utils.auth import create_access_token, hash_password


def _default_test_db_url() -> str:
    explicit = os.getenv("TEST_DATABASE_URL")
    if explicit:
        return explicit
    for port in (5433, 5432):
        try:
            conn = psycopg2.connect(
                host="localhost",
                port=port,
                user="pharma",
                password="pharma123",
                dbname=os.getenv("TEST_DATABASE_ADMIN_DB", "postgres"),
                connect_timeout=2,
            )
            conn.close()
            return f"postgresql+asyncpg://pharma:pharma123@localhost:{port}/virtualpharma_test"
        except psycopg2.OperationalError:
            continue
    raise RuntimeError(
        "No reachable PostgreSQL test database found on localhost:5433 or localhost:5432. "
        "Start the Docker Compose stack or set TEST_DATABASE_URL explicitly."
    )


TEST_DB_URL = _default_test_db_url()


def ensure_test_database(database_url: str) -> None:
    """Create the PostgreSQL test database if it does not already exist."""
    url = make_url(database_url)
    admin_db = os.getenv("TEST_DATABASE_ADMIN_DB", "postgres")
    conn = psycopg2.connect(
        host=url.host or "localhost",
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname=admin_db,
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (url.database,))
            if cursor.fetchone() is None:
                cursor.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        conn.close()


@pytest_asyncio.fixture
async def test_engine():
    """Create async engine for a test, set up and tear down schema."""
    ensure_test_database(TEST_DB_URL)
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Yield a fresh DB session for each test, with rollback for isolation."""
    test_session_local = async_sessionmaker(test_engine, expire_on_commit=False)
    async with test_session_local() as session:
        yield session
        await session.rollback()
        await session.close()


@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Yield an HTTPX async client with DB dependency override."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_token(db_session: AsyncSession) -> str:
    """Create a test user directly in the DB and return a JWT."""
    test_user = User(
        email="test@pharma.com",
        hashed_password=hash_password("TestPass123!"),
        full_name="Test User",
    )
    db_session.add(test_user)
    await db_session.commit()
    return create_access_token({"sub": test_user.email, "user_id": str(test_user.id)})


@pytest_asyncio.fixture
async def auth_headers(auth_token: str) -> dict:
    """Provide valid JWT auth headers for protected endpoint tests."""
    return {"Authorization": f"Bearer {auth_token}"}
