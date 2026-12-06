import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration


def test_users_requires_authentication_and_admin_for_listing(
    database_client: TestClient,
    auth_headers,
) -> None:
    assert database_client.get("/users").status_code == 401
    assert (
        database_client.get(
            "/users",
            headers={"Authorization": "Bearer invalid-token"},
        ).status_code
        == 401
    )

    client_response = database_client.get(
        "/users",
        headers=auth_headers(UserRole.CLIENT),
    )
    assert client_response.status_code == 403

    admin_response = database_client.get(
        "/users",
        headers=auth_headers(UserRole.ADMIN),
    )
    assert admin_response.status_code == 200
    assert [user["role"] for user in admin_response.json()] == [
        "client",
        "provider",
        "admin",
    ]


def test_users_admin_crud_duplicate_and_self_read(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    admin_headers = auth_headers(UserRole.ADMIN)
    client_headers = auth_headers(UserRole.CLIENT)
    client_id = database_test_users[UserRole.CLIENT].id

    own_response = database_client.get(
        f"/users/{client_id}",
        headers=client_headers,
    )
    assert own_response.status_code == 200
    assert own_response.json()["id"] == client_id

    created = database_client.post(
        "/users",
        headers=admin_headers,
        json={"email": "new-client@example.com", "full_name": "New Client"},
    )
    assert created.status_code == 201
    created_user = created.json()
    assert created_user["role"] == "client"

    duplicate = database_client.post(
        "/users",
        headers=admin_headers,
        json={"email": "NEW-CLIENT@example.com", "full_name": "Duplicate"},
    )
    assert duplicate.status_code == 409
    assert "detail" in duplicate.json()

    updated = database_client.put(
        f"/users/{created_user['id']}",
        headers=admin_headers,
        json={"email": "updated-client@example.com", "full_name": "Updated Client"},
    )
    assert updated.status_code == 200
    assert updated.json()["email"] == "updated-client@example.com"

    other_user_access = database_client.get(
        f"/users/{created_user['id']}",
        headers=client_headers,
    )
    assert other_user_access.status_code == 404

    deleted = database_client.delete(
        f"/users/{created_user['id']}",
        headers=admin_headers,
    )
    assert deleted.status_code == 204
    assert (
        database_client.get(
            f"/users/{created_user['id']}",
            headers=admin_headers,
        ).status_code
        == 404
    )
