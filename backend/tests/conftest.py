import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import jwt
from datetime import datetime, timedelta, timezone


TEST_JWT_SECRET = "test-secret-key-at-least-32-characters-long"
TEST_SUPERADMIN = {
    "id": "user-super-1",
    "email": "admin@test.com",
    "name": "Super Admin",
    "role": "superadmin",
}
TEST_ADMIN = {
    "id": "user-admin-1",
    "email": "admin2@test.com",
    "name": "Regular Admin",
    "role": "admin",
}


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
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:test-token")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "test-service-key")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    monkeypatch.setenv("SUPERADMIN_EMAIL", "admin@test.com")


@pytest.fixture
def mock_db():
    with patch("app.database.get_db") as mock:
        db = MagicMock()
        mock.return_value = db
        yield db


@pytest.fixture
def client(mock_db):
    # Patch telegram Application to prevent real bot init
    with patch("app.services.bot.build_application") as mock_app:
        mock_app.return_value = MagicMock()
        with patch("app.main.build_application", mock_app):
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
