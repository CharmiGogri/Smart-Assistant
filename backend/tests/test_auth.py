import pytest
import respx
import httpx
from unittest.mock import patch, AsyncMock
from app.models.db_models import User


def _make_user(**kwargs) -> User:
    defaults = {
        "id": "uid-1", "email": "test@test.com", "name": "Test",
        "avatar_url": None, "role": "admin",
    }
    from datetime import datetime, timezone
    u = User(**{**defaults, **kwargs})
    u.created_at = datetime.now(timezone.utc)
    return u


def test_google_login_new_user(client):
    google_payload = {
        "sub": "g-123", "email": "new@test.com", "name": "New User",
        "picture": "https://example.com/pic.jpg", "aud": "test-google-client-id",
    }
    new_user = _make_user(id="new-id", email="new@test.com", name="New User", role="admin")

    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json=google_payload)
        )
        with patch("app.routers.auth.get_or_create_user", new_callable=AsyncMock, return_value=new_user):
            response = client.post("/api/auth/google", json={"id_token": "fake"})

    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    assert data["user"]["email"] == "new@test.com"
    assert data["user"]["role"] == "admin"


def test_google_login_superadmin_email(client):
    google_payload = {
        "sub": "g-super", "email": "admin@test.com", "name": "Super",
        "picture": None, "aud": "test-google-client-id",
    }
    super_user = _make_user(id="super-id", email="admin@test.com", name="Super", role="superadmin")

    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json=google_payload)
        )
        with patch("app.routers.auth.get_or_create_user", new_callable=AsyncMock, return_value=super_user):
            response = client.post("/api/auth/google", json={"id_token": "fake"})

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "superadmin"


def test_google_login_invalid_token(client):
    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(400, json={"error": "invalid_token"})
        )
        response = client.post("/api/auth/google", json={"id_token": "bad"})
    assert response.status_code == 401


def test_google_login_wrong_audience(client):
    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json={"aud": "wrong-id", "email": "x@x.com"})
        )
        response = client.post("/api/auth/google", json={"id_token": "bad"})
    assert response.status_code == 401
