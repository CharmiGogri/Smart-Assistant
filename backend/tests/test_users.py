import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from app.models.db_models import User


def _make_user(id="u1", email="a@test.com", name="Alice", role="admin") -> User:
    u = User(id=id, email=email, name=name, role=role)
    u.created_at = datetime.now(timezone.utc)
    return u


def _mock_session_scalar(value):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = [value] if value else []
    session = AsyncMock()
    session.execute = AsyncMock(return_value=result)
    session.delete = AsyncMock()
    session.commit = AsyncMock()
    return session


def test_list_users_superadmin(client, superadmin_headers):
    users = [_make_user("u1"), _make_user("u2", "b@test.com", "Bob")]
    result = MagicMock()
    result.scalars.return_value.all.return_value = users
    session = AsyncMock()
    session.execute = AsyncMock(return_value=result)

    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: session
    response = client.get("/api/users", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_users_admin_forbidden(client, admin_headers):
    response = client.get("/api/users", headers=admin_headers)
    assert response.status_code == 403


def test_get_me(client, admin_headers):
    u = _make_user("user-admin-1", "admin2@test.com", "Regular Admin", "admin")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_scalar(u)
    response = client.get("/api/users/me", headers=admin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200


def test_update_role_superadmin(client, superadmin_headers):
    u = _make_user("u1")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_scalar(u)
    response = client.put("/api/users/u1/role", json={"role": "superadmin"}, headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200


def test_update_role_invalid(client, superadmin_headers):
    response = client.put("/api/users/u1/role", json={"role": "owner"}, headers=superadmin_headers)
    assert response.status_code == 400


def test_delete_self_forbidden(client, superadmin_headers):
    response = client.delete("/api/users/user-super-1", headers=superadmin_headers)
    assert response.status_code == 400


def test_delete_user_superadmin(client, superadmin_headers):
    u = _make_user("u2")
    from app.database import get_session
    from app.main import app
    app.dependency_overrides[get_session] = lambda: _mock_session_scalar(u)
    response = client.delete("/api/users/u2", headers=superadmin_headers)
    app.dependency_overrides.clear()
    assert response.status_code == 200
