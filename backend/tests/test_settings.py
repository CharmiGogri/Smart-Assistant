import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from app.models.db_models import Setting


def _make_setting(key: str, value: str) -> Setting:
    s = Setting(key=key, value=value)
    s.updated_at = datetime.now(timezone.utc)
    return s


def _mock_session_with(result_value):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = result_value
    session = AsyncMock()
    session.execute = AsyncMock(return_value=mock_result)
    session.add = MagicMock()
    session.commit = AsyncMock()
    return session


def test_get_summary_format_exists(client, superadmin_headers):
    setting = _make_setting("summary_format", "Custom format {date}")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_with(setting)
    response = client.get("/api/settings/summary-format", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert "Custom format" in response.json()["value"]


def test_get_summary_format_empty(client, admin_headers):
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_with(None)
    response = client.get("/api/settings/summary-format", headers=admin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["value"] == ""


def test_update_summary_format_superadmin(client, superadmin_headers):
    setting = _make_setting("summary_format", "old")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_with(setting)
    response = client.put(
        "/api/settings/summary-format",
        json={"value": "New format {date} {duration}"},
        headers=superadmin_headers,
    )
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_update_summary_format_admin_forbidden(client, admin_headers):
    response = client.put("/api/settings/summary-format", json={"value": "x"}, headers=admin_headers)
    assert response.status_code == 403


def test_settings_requires_auth(client):
    response = client.get("/api/settings/summary-format")
    assert response.status_code == 403
