"""
Shared test fixtures for the MemberInsight test suite.

All tests run against a dedicated ``memberinsight_test`` database so the
development database (and its seeded data) is never touched. The test
database is created on first use, its schema is rebuilt from the ORM
models at the start of each session, and every table (including
``officers``) is truncated after each test for clean state.
"""
import asyncio
import uuid
from datetime import date

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.api.config import get_settings
from src.api.database import Base
from src.api.main import app
from src.api.dependencies import get_db
import src.api.models  # noqa: F401 — populates Base.metadata
from src.api.models import Member, Skill, Event, Officer
from src.api.security import create_access_token, hash_password

settings = get_settings()

# Dedicated test database: same server/credentials as the dev DB,
# different database name.
DEV_DB_URL = settings.DATABASE_URL
TEST_DB_NAME = "memberinsight_test"
TEST_DB_URL = DEV_DB_URL.rpartition("/")[0] + f"/{TEST_DB_NAME}"

# Tables to truncate between tests (in FK-safe order)
TRUNCATE_TABLES = [
    "engagement_scores",
    "travel_grant_applications",
    "event_participation",
    "certifications",
    "member_skill",
    "members",
    "skills",
    "events",
    "officers",
]


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def _test_database():
    """Create the test database (if needed) and its schema, once per session."""
    # Connect to the admin 'postgres' database to create the test DB.
    admin_url = DEV_DB_URL.rpartition("/")[0] + "/postgres"
    admin_engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        async with admin_engine.connect() as conn:
            exists = (
                await conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :name"),
                    {"name": TEST_DB_NAME},
                )
            ).scalar()
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    finally:
        await admin_engine.dispose()

    # Rebuild the schema from the current ORM models.
    engine = create_async_engine(TEST_DB_URL)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        yield
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(_test_database):
    """
    Provide an async session against the test database. After the test,
    truncate all tables to ensure clean state.
    """
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.connect() as conn:
        session = AsyncSession(bind=conn, expire_on_commit=False)
        yield session
        await session.close()

        # Clean up: truncate all tables
        for table in TRUNCATE_TABLES:
            await conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
        await conn.commit()
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ── Auth fixtures (JWT + RBAC) ──

TEST_OFFICER_PASSWORD = "test-password-123"


@pytest_asyncio.fixture(scope="function")
async def officer(db_session: AsyncSession) -> Officer:
    """A regular (non-admin) officer for RBAC tests."""
    officer = Officer(
        email=f"officer.{uuid.uuid4().hex[:8]}@test.com",
        password_hash=hash_password(TEST_OFFICER_PASSWORD),
        nom="Test Officer",
        role="officer",
    )
    db_session.add(officer)
    await db_session.flush()
    return officer


@pytest_asyncio.fixture(scope="function")
async def admin_officer(db_session: AsyncSession) -> Officer:
    """An admin officer (can manage officers)."""
    officer = Officer(
        email=f"admin.{uuid.uuid4().hex[:8]}@test.com",
        password_hash=hash_password(TEST_OFFICER_PASSWORD),
        nom="Test Admin",
        role="admin",
    )
    db_session.add(officer)
    await db_session.flush()
    return officer


@pytest_asyncio.fixture(scope="function")
async def super_admin_officer(db_session: AsyncSession) -> Officer:
    """A super admin officer (registrations, audit, predefined data)."""
    officer = Officer(
        email=f"superadmin.{uuid.uuid4().hex[:8]}@test.com",
        password_hash=hash_password(TEST_OFFICER_PASSWORD),
        nom="Super Admin",
        role="super_admin",
    )
    db_session.add(officer)
    await db_session.flush()
    return officer


@pytest_asyncio.fixture(scope="function")
async def auth_client(db_session: AsyncSession, officer: Officer):
    """HTTP client authenticated as a regular officer (real JWT path)."""
    token = create_access_token(str(officer.id))

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def super_admin_client(db_session: AsyncSession, super_admin_officer: Officer):
    """HTTP client authenticated as a super admin (real JWT path)."""
    token = create_access_token(str(super_admin_officer.id))

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def admin_client(db_session: AsyncSession, admin_officer: Officer):
    """HTTP client authenticated as an admin officer (real JWT path)."""
    token = create_access_token(str(admin_officer.id))

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ── Pre-seeded Data Fixtures ──

@pytest_asyncio.fixture
async def seeded_member(db_session: AsyncSession) -> Member:
    member = Member(
        id=uuid.uuid4(),
        nom="TestUser",
        prenom="TestPrenom",
        email=f"test.{uuid.uuid4().hex[:8]}@test.com",
        annee="2A",
        specialite="DataScience",
        date_adhesion=date(2024, 6, 1),
        is_active=True,
    )
    db_session.add(member)
    await db_session.flush()
    return member


@pytest_asyncio.fixture
async def seeded_skill(db_session: AsyncSession) -> Skill:
    skill = Skill(nom=f"Skill_{uuid.uuid4().hex[:6]}")
    db_session.add(skill)
    await db_session.flush()
    return skill


@pytest_asyncio.fixture
async def seeded_event(db_session: AsyncSession) -> Event:
    event = Event(
        titre="Test Event",
        date=date(2026, 7, 1),
        type="Workshop",
    )
    db_session.add(event)
    await db_session.flush()
    return event
