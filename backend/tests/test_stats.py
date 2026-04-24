import pytest
from unittest.mock import AsyncMock, MagicMock


def _mock_stats_session():
    session = AsyncMock()
    row = MagicMock()
    row.total = 5
    row.done = 4
    row.failed = 1
    row.pending = 0
    count_result = MagicMock()
    count_result.one.return_value = row
    count_result.scalar_one.return_value = 3
    session.execute = AsyncMock(return_value=count_result)
    return session


def test_stats_superadmin(client, superadmin_headers):
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_stats_session()
    response = client.get("/api/stats", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "recent_activity" in data
    assert len(data["recent_activity"]) == 7


def test_stats_requires_auth(client):
    response = client.get("/api/stats")
    assert response.status_code == 403


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
