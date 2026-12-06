from datetime import date, timedelta

import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration


def test_meal_plan_routes_scope_clients_providers_and_admins(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    client_id = database_test_users[UserRole.CLIENT].id
    provider_id = database_test_users[UserRole.PROVIDER].id
    client_headers = auth_headers(UserRole.CLIENT)
    provider_headers = auth_headers(UserRole.PROVIDER)
    admin_headers = auth_headers(UserRole.ADMIN)

    assignment = database_client.post(
        f"/providers/{provider_id}/clients",
        json={"client_id": client_id},
        headers=admin_headers,
    )
    assert assignment.status_code == 201

    start = date.today()
    end = start + timedelta(days=30)
    payload = {
        "client_id": client_id,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "is_active": True,
    }
    created = database_client.post(
        "/meal-plans",
        json=payload,
        headers=provider_headers,
    )
    assert created.status_code == 201
    plan_id = created.json()["id"]

    assert (
        database_client.get(
            "/meal-plans",
            headers=client_headers,
        ).json()[0]["id"]
        == plan_id
    )
    assert (
        database_client.get(
            f"/meal-plans/{plan_id}",
            headers=provider_headers,
        ).status_code
        == 200
    )

    conflict = database_client.post(
        "/meal-plans",
        json=payload,
        headers=admin_headers,
    )
    assert conflict.status_code == 409

    updated = database_client.put(
        f"/meal-plans/{plan_id}",
        json={
            "start_date": (start + timedelta(days=1)).isoformat(),
            "end_date": end.isoformat(),
            "is_active": False,
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["is_active"] is False

    deleted = database_client.delete(
        f"/meal-plans/{plan_id}",
        headers=provider_headers,
    )
    assert deleted.status_code == 204
    assert (
        database_client.get(
            f"/meal-plans/{plan_id}",
            headers=admin_headers,
        ).status_code
        == 404
    )


def test_meal_plan_routes_reject_unassigned_provider_and_bad_dates(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    admin_headers = auth_headers(UserRole.ADMIN)
    provider_headers = auth_headers(UserRole.PROVIDER)
    client_id = database_test_users[UserRole.CLIENT].id
    payload = {
        "client_id": client_id,
        "start_date": "2026-02-01",
        "end_date": "2026-01-01",
    }

    invalid = database_client.post(
        "/meal-plans",
        json=payload,
        headers=admin_headers,
    )
    assert invalid.status_code == 422

    unassigned = database_client.post(
        "/meal-plans",
        json={
            "client_id": client_id,
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
        },
        headers=provider_headers,
    )
    assert unassigned.status_code == 404
