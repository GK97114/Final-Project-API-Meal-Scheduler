import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration


def test_provider_client_routes_enforce_admin_assignment_and_scoped_listing(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    provider_id = database_test_users[UserRole.PROVIDER].id
    client_id = database_test_users[UserRole.CLIENT].id
    admin_headers = auth_headers(UserRole.ADMIN)
    provider_headers = auth_headers(UserRole.PROVIDER)
    client_headers = auth_headers(UserRole.CLIENT)

    assert (
        database_client.get(
            f"/providers/{provider_id}/clients",
            headers=client_headers,
        ).status_code
        == 403
    )

    assignment = database_client.post(
        f"/providers/{provider_id}/clients",
        json={"client_id": client_id},
        headers=admin_headers,
    )
    assert assignment.status_code == 201
    assert assignment.json()["provider_id"] == provider_id
    assert assignment.json()["client_id"] == client_id

    listed_by_provider = database_client.get(
        f"/providers/{provider_id}/clients",
        headers=provider_headers,
    )
    assert listed_by_provider.status_code == 200
    assert listed_by_provider.json()[0]["client_id"] == client_id

    listed_by_admin = database_client.get(
        f"/providers/{provider_id}/clients",
        headers=admin_headers,
    )
    assert listed_by_admin.status_code == 200
    assert len(listed_by_admin.json()) == 1

    duplicate = database_client.post(
        f"/providers/{provider_id}/clients",
        json={"client_id": client_id},
        headers=admin_headers,
    )
    assert duplicate.status_code == 409

    not_admin = database_client.post(
        f"/providers/{provider_id}/clients",
        json={"client_id": client_id},
        headers=provider_headers,
    )
    assert not_admin.status_code == 403


def test_provider_client_routes_reject_missing_ids_and_invalid_payloads(
    database_client: TestClient,
    auth_headers,
) -> None:
    admin_headers = auth_headers(UserRole.ADMIN)
    assert (
        database_client.get(
            "/providers/99999/clients",
            headers=admin_headers,
        ).status_code
        == 404
    )
    assert (
        database_client.post(
            "/providers/99999/clients",
            json={"client_id": 1},
            headers=admin_headers,
        ).status_code
        == 404
    )

    invalid = database_client.post(
        "/providers/2/clients",
        json={"client_id": 0},
        headers=admin_headers,
    )
    assert invalid.status_code == 422
