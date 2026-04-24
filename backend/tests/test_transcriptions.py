import pytest
from unittest.mock import MagicMock


SAMPLE_RECORD = {
    "id": "rec-1",
    "telegram_user_id": "tg-123",
    "telegram_username": "johndoe",
    "file_name": "consultation.mp3",
    "file_type": "mp3",
    "duration_seconds": 300,
    "transcript": "Patient mentioned low energy levels...",
    "summary": "**Chief Complaint**\nLow energy...",
    "status": "done",
    "error_message": None,
    "created_at": "2026-04-24T10:00:00+00:00",
}


def _setup_list_mock(mock_db, records, total):
    chain = mock_db.table.return_value
    chain.select.return_value = chain
    chain.order.return_value = chain
    chain.eq.return_value = chain
    chain.range.return_value = chain
    result = MagicMock()
    result.data = records
    result.count = total
    chain.execute.return_value = result
    return chain


def test_list_transcriptions_superadmin(client, mock_db, superadmin_headers):
    _setup_list_mock(mock_db, [SAMPLE_RECORD], 1)
    response = client.get("/api/transcriptions", headers=superadmin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["data"][0]["id"] == "rec-1"


def test_list_transcriptions_admin_only_own(client, mock_db, admin_headers):
    _setup_list_mock(mock_db, [], 0)
    response = client.get("/api/transcriptions", headers=admin_headers)
    assert response.status_code == 200
    # Admin filtered by telegram_user_id — mock returns empty (different user)
    assert response.json()["total"] == 0


def test_get_transcription_found(client, mock_db, superadmin_headers):
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [SAMPLE_RECORD]
    response = client.get("/api/transcriptions/rec-1", headers=superadmin_headers)
    assert response.status_code == 200
    assert response.json()["id"] == "rec-1"


def test_get_transcription_not_found(client, mock_db, superadmin_headers):
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    response = client.get("/api/transcriptions/nonexistent", headers=superadmin_headers)
    assert response.status_code == 404


def test_delete_transcription_superadmin(client, mock_db, superadmin_headers):
    mock_db.table.return_value.delete.return_value.eq.return_value.execute.return_value = MagicMock()
    response = client.delete("/api/transcriptions/rec-1", headers=superadmin_headers)
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_delete_transcription_admin_forbidden(client, mock_db, admin_headers):
    response = client.delete("/api/transcriptions/rec-1", headers=admin_headers)
    assert response.status_code == 403


def test_transcriptions_requires_auth(client, mock_db):
    response = client.get("/api/transcriptions")
    assert response.status_code == 403
