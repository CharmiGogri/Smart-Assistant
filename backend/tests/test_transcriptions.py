import pytest
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock, MagicMock
from sqlalchemy.engine import Result
from app.models.db_models import Transcription


def _make_record(**kwargs) -> Transcription:
    defaults = {
        "id": "rec-1", "telegram_user_id": "tg-123", "telegram_username": "johndoe",
        "file_name": "consult.mp3", "file_type": "mp3", "duration_seconds": 300,
        "transcript": "Patient said...", "summary": "**Chief Complaint**\n...",
        "status": "done", "error_message": None,
    }
    r = Transcription(**{**defaults, **kwargs})
    r.created_at = datetime.now(timezone.utc)
    return r


def _scalar_result(value):
    m = MagicMock(spec=Result)
    m.scalar_one_or_none.return_value = value
    m.scalar_one.return_value = value if value is not None else 0
    m.scalars.return_value.all.return_value = [value] if value else []
    return m


def _scalar_many(items, count=None):
    m = MagicMock(spec=Result)
    m.scalars.return_value.all.return_value = items
    m.scalar_one.return_value = count if count is not None else len(items)
    return m


def test_list_superadmin(client, superadmin_headers):
    record = _make_record()
    with patch("app.routers.transcriptions.get_session") as mock_dep:
        session = AsyncMock()
        session.execute = AsyncMock(side_effect=[
            _scalar_result(1),   # count
            _scalar_many([record], 1),  # rows
        ])
        mock_dep.return_value.__aenter__ = AsyncMock(return_value=session)
        mock_dep.return_value.__aexit__ = AsyncMock(return_value=False)

        from app.database import get_session
        from app.main import app
        app.dependency_overrides[get_session] = lambda: session

        response = client.get("/api/transcriptions", headers=superadmin_headers)
        app.dependency_overrides.clear()

    assert response.status_code == 200


def test_transcriptions_requires_auth(client):
    response = client.get("/api/transcriptions")
    assert response.status_code == 403


def test_delete_transcription_admin_forbidden(client, admin_headers):
    response = client.delete("/api/transcriptions/rec-1", headers=admin_headers)
    assert response.status_code == 403


def test_delete_transcription_superadmin(client, superadmin_headers):
    record = _make_record()
    from app.database import get_session
    from app.main import app

    async def override():
        session = AsyncMock()
        session.execute = AsyncMock(return_value=_scalar_result(record))
        session.delete = AsyncMock()
        session.commit = AsyncMock()
        return session

    app.dependency_overrides[get_session] = override
    response = client.delete("/api/transcriptions/rec-1", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["success"] is True
