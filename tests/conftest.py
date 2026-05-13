"""
Shared test fixtures for the Contacts application test suite.

Provides database fixtures (async SQLite), test client, and
helper functions for creating test users and tokens.
"""

import asyncio
from datetime import datetime, date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from src.database.models import Base, User, Contact, Role
from src.database.db import get_db
from src.services.auth import Hash, create_access_token

from main import app


# ──────────────── Database fixtures (integration tests) ────────────────

TEST_DB_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DB_URL, echo=False)
TestingSessionLocal = async_sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


@pytest_asyncio.fixture(scope="module")
async def setup_database():
    """Create all tables before tests and drop them after."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture()
async def db_session(setup_database):
    """Provide a clean database session per test."""
    async with TestingSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture()
async def client(db_session):
    """
    Provide an async HTTP test client with overridden DB dependency.
    Also patches Redis cache to avoid needing a running Redis.
    """
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with patch("src.services.auth.get_user_from_cache", return_value=None), \
         patch("src.services.auth.set_user_to_cache", new_callable=AsyncMock):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.clear()


# ──────────────── Helper fixtures ────────────────

hash_handler = Hash()

TEST_USER_EMAIL = "testuser@example.com"
TEST_USER_PASSWORD = "testpassword123"
TEST_USER_USERNAME = "testuser"


@pytest_asyncio.fixture()
async def test_user(db_session: AsyncSession):
    """Create and return a test user in the database."""
    hashed_pw = hash_handler.get_password_hash(TEST_USER_PASSWORD)
    user = User(
        username=TEST_USER_USERNAME,
        email=TEST_USER_EMAIL,
        hashed_password=hashed_pw,
        confirmed=True,
        avatar="https://example.com/avatar.png",
        role=Role.user,
        created_at=datetime.now(),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture()
async def admin_user(db_session: AsyncSession):
    """Create and return an admin user in the database."""
    hashed_pw = hash_handler.get_password_hash("adminpassword123")
    user = User(
        username="adminuser",
        email="admin@example.com",
        hashed_password=hashed_pw,
        confirmed=True,
        avatar="https://example.com/admin-avatar.png",
        role=Role.admin,
        created_at=datetime.now(),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture()
async def test_user_token(test_user):
    """Return a valid access token for the test user."""
    return await create_access_token(data={"sub": test_user.email})


@pytest_asyncio.fixture()
async def admin_user_token(admin_user):
    """Return a valid access token for the admin user."""
    return await create_access_token(data={"sub": admin_user.email})


@pytest_asyncio.fixture()
async def test_contact(db_session: AsyncSession, test_user):
    """Create and return a test contact for the test user."""
    contact = Contact(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+380501234567",
        birth_date=date(1990, 6, 15),
        additional_data="Test contact",
        user_id=test_user.id,
        created_at=datetime.now(),
    )
    db_session.add(contact)
    await db_session.commit()
    await db_session.refresh(contact)
    return contact


# ──────────────── Mock session fixture (unit tests) ────────────────

@pytest.fixture()
def mock_session():
    """Return a mock AsyncSession for unit tests."""
    session = AsyncMock(spec=AsyncSession)
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.delete = AsyncMock()
    session.add = MagicMock()
    return session
