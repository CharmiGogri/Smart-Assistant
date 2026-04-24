import pytest
import jwt
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool

TEST_JWT_SECRET = "test-secret-key-at-least-32-characters-long"
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

TEST_SUPERADMIN = {"id": "user-super-1", "email": "admin@test.com", "name": "Super Admin", "role": "superadmin"}
TEST_ADMIN = {"id": "user-admin-1", "email": "admin2@test.com", "name": "Regular Admin", "role": "admin"}


def make_token(user: dict) -> str:
    payload = {
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(days=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_DB_URL)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:test-token")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    monkeypatch.setenv("SUPERADMIN_EMAIL", "admin@test.com")


@pytest.fixture
async def db_session():
    """In-memory SQLite session for tests."""
    from app.database import Base
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def client():
    with patch("app.services.bot.build_application") as mock_bot:
        mock_bot.return_value = MagicMock()
        mock_bot.return_value.initialize = AsyncMock()
        mock_bot.return_value.start = AsyncMock()
        mock_bot.return_value.stop = AsyncMock()
        mock_bot.return_value.shutdown = AsyncMock()
        with patch("app.main.build_application", mock_bot):
            with patch("app.database.create_tables", new_callable=AsyncMock):
                from app.config import get_settings
                get_settings.cache_clear()
                from app.main import app
                with TestClient(app, raise_server_exceptions=True) as c:
                    yield c


@pytest.fixture
def superadmin_headers():
    return {"Authorization": f"Bearer {make_token(TEST_SUPERADMIN)}"}


@pytest.fixture
def admin_headers():
    return {"Authorization": f"Bearer {make_token(TEST_ADMIN)}"}


@pytest.fixture
def mock_session():
    """Mock AsyncSession for router tests."""
    session = AsyncMock(spec=AsyncSession)
    return session
