import pytest
from unittest.mock import MagicMock, call


def _mock_count(mock_db, counts: dict):
    """
    counts: {"all": 10, "done": 7, "failed": 1, "pending": 1, "processing": 1, "users": 3}
    """
    status_counts = {
        "done": counts.get("done", 0),
        "failed": counts.get("failed", 0),
        "pending": counts.get("pending", 0),
        "processing": counts.get("processing", 0),
    }

    def side_effect(*args, **kwargs):
        chain = MagicMock()
        chain.select.return_value = chain
        chain.eq.return_value = chain
        chain.gte.return_value = chain
        chain.lte.return_value = chain
        chain.order.return_value = chain

        result = MagicMock()
        result.data = []
        result.count = counts.get("all", 0)
        chain.execute.return_value = result
        return chain

    mock_db.table.side_effect = side_effect


def test_stats_superadmin(client, mock_db, superadmin_headers):
    _mock_count(mock_db, {"all": 5, "done": 4, "failed": 1, "pending": 0, "processing": 0, "users": 2})
    response = client.get("/api/stats", headers=superadmin_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "done" in data
    assert "failed" in data
    assert "pending" in data
    assert "recent_activity" in data
    assert len(data["recent_activity"]) == 7


def test_stats_admin(client, mock_db, admin_headers):
    _mock_count(mock_db, {"all": 2})
    response = client.get("/api/stats", headers=admin_headers)
    assert response.status_code == 200
    # Admin doesn't get total_users in a meaningful way
    assert "total" in response.json()


def test_stats_requires_auth(client, mock_db):
    response = client.get("/api/stats")
    assert response.status_code == 403


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
