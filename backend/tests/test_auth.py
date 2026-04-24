import pytest
import respx
import httpx
from unittest.mock import patch


@pytest.mark.asyncio
async def test_google_login_new_user(client, mock_db):
    google_payload = {
        "sub": "google-uid-123",
        "email": "newuser@test.com",
        "name": "New User",
        "picture": "https://example.com/pic.jpg",
        "aud": "test-google-client-id",
    }

    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    mock_db.table.return_value.insert.return_value.execute.return_value.data = [{
        "id": "new-user-id",
        "email": "newuser@test.com",
        "name": "New User",
        "avatar_url": "https://example.com/pic.jpg",
        "role": "admin",
        "created_at": "2026-01-01T00:00:00+00:00",
    }]

    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json=google_payload)
        )
        response = client.post("/api/auth/google", json={"id_token": "fake-id-token"})

    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    assert data["user"]["email"] == "newuser@test.com"
    assert data["user"]["role"] == "admin"


@pytest.mark.asyncio
async def test_google_login_superadmin_email(client, mock_db):
    google_payload = {
        "sub": "google-uid-super",
        "email": "admin@test.com",  # matches SUPERADMIN_EMAIL
        "name": "Super Admin",
        "picture": None,
        "aud": "test-google-client-id",
    }

    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    mock_db.table.return_value.insert.return_value.execute.return_value.data = [{
        "id": "super-id",
        "email": "admin@test.com",
        "name": "Super Admin",
        "avatar_url": None,
        "role": "superadmin",
        "created_at": "2026-01-01T00:00:00+00:00",
    }]

    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json=google_payload)
        )
        response = client.post("/api/auth/google", json={"id_token": "fake-id-token"})

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "superadmin"


def test_google_login_invalid_token(client, mock_db):
    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(400, json={"error": "invalid_token"})
        )
        response = client.post("/api/auth/google", json={"id_token": "bad-token"})

    assert response.status_code == 401


def test_google_login_wrong_audience(client, mock_db):
    with respx.mock:
        respx.get("https://oauth2.googleapis.com/tokeninfo").mock(
            return_value=httpx.Response(200, json={"aud": "wrong-client-id", "email": "x@x.com"})
        )
        response = client.post("/api/auth/google", json={"id_token": "bad-token"})

    assert response.status_code == 401
