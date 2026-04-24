import pytest
from unittest.mock import MagicMock

SAMPLE_USERS = [
    {"id": "u1", "email": "a@test.com", "name": "Alice", "role": "admin", "avatar_url": None, "created_at": "2026-01-01T00:00:00+00:00"},
    {"id": "u2", "email": "b@test.com", "name": "Bob", "role": "admin", "avatar_url": None, "created_at": "2026-01-02T00:00:00+00:00"},
]


def test_list_users_superadmin(client, mock_db, superadmin_headers):
    mock_db.table.return_value.select.return_value.order.return_value.execute.return_value.data = SAMPLE_USERS
    response = client.get("/api/users", headers=superadmin_headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_users_admin_forbidden(client, mock_db, admin_headers):
    response = client.get("/api/users", headers=admin_headers)
    assert response.status_code == 403


def test_get_me(client, mock_db, admin_headers):
    mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [SAMPLE_USERS[0]]
    response = client.get("/api/users/me", headers=admin_headers)
    assert response.status_code == 200


def test_update_role_superadmin(client, mock_db, superadmin_headers):
    mock_db.table.return_value.update.return_value.eq.return_value.execute.return_value = MagicMock()
    response = client.put("/api/users/u1/role", json={"role": "superadmin"}, headers=superadmin_headers)
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_update_role_invalid(client, mock_db, superadmin_headers):
    response = client.put("/api/users/u1/role", json={"role": "owner"}, headers=superadmin_headers)
    assert response.status_code == 400


def test_delete_user_superadmin(client, mock_db, superadmin_headers):
    mock_db.table.return_value.delete.return_value.eq.return_value.execute.return_value = MagicMock()
    response = client.delete("/api/users/u1", headers=superadmin_headers)
    assert response.status_code == 200


def test_delete_self_forbidden(client, mock_db, superadmin_headers):
    # superadmin trying to delete themselves (id = "user-super-1" from conftest)
    response = client.delete("/api/users/user-super-1", headers=superadmin_headers)
    assert response.status_code == 400
