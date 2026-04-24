import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from app.models.db_models import Setting


def _make_setting(value: str) -> Setting:
    s = Setting(key="groq_api_key", value=value)
    s.updated_at = datetime.now(timezone.utc)
    return s


def _mock_session(setting):
    result = MagicMock()
    result.scalar_one_or_none.return_value = setting
    session = AsyncMock()
    session.execute = AsyncMock(return_value=result)
    session.add = MagicMock()
    session.delete = AsyncMock()
    session.commit = AsyncMock()
    return session


def test_get_groq_key_set(client, superadmin_headers):
    setting = _make_setting("gsk_abc123defghijklmnop")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session(setting)
    response = client.get("/api/config/groq-key", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    data = response.json()
    assert data["is_set"] is True
    assert data["preview"].endswith("mnop")
    assert "•" in data["preview"]


def test_get_groq_key_not_set(client, superadmin_headers):
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session(None)
    response = client.get("/api/config/groq-key", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["is_set"] is False


def test_update_groq_key_superadmin(client, superadmin_headers):
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session(None)
    response = client.put("/api/config/groq-key", json={"value": "gsk_newkey123"}, headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_update_groq_key_empty_rejected(client, superadmin_headers):
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session(None)
    response = client.put("/api/config/groq-key", json={"value": "  "}, headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 400


def test_update_groq_key_admin_forbidden(client, admin_headers):
    response = client.put("/api/config/groq-key", json={"value": "gsk_x"}, headers=admin_headers)
    assert response.status_code == 403


def test_delete_groq_key_superadmin(client, superadmin_headers):
    setting = _make_setting("gsk_old")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session(setting)
    response = client.delete("/api/config/groq-key", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
