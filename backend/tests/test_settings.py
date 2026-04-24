import pytest
from unittest.mock import MagicMock


def test_get_summary_format_exists(client, mock_db, superadmin_headers):
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
        {"value": "My custom format {date}", "updated_at": "2026-04-01T00:00:00+00:00"}
    ]
    response = client.get("/api/settings/summary-format", headers=superadmin_headers)
    assert response.status_code == 200
    assert "My custom format" in response.json()["value"]


def test_get_summary_format_empty(client, mock_db, admin_headers):
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    response = client.get("/api/settings/summary-format", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["value"] == ""


def test_update_summary_format_superadmin(client, mock_db, superadmin_headers):
    # Simulate existing record
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [{"key": "summary_format"}]
    mock_db.table.return_value.update.return_value.eq.return_value.execute.return_value = MagicMock()

    response = client.put(
        "/api/settings/summary-format",
        json={"value": "New format {date} {duration}"},
        headers=superadmin_headers,
    )
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_update_summary_format_admin_forbidden(client, mock_db, admin_headers):
    response = client.put(
        "/api/settings/summary-format",
        json={"value": "should fail"},
        headers=admin_headers,
    )
    assert response.status_code == 403


def test_settings_requires_auth(client, mock_db):
    response = client.get("/api/settings/summary-format")
    assert response.status_code == 403
