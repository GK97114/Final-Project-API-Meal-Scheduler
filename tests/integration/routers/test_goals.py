from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration


def test_goal_routes_enforce_assignment_read_write_and_validation(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    client_id = database_test_users[UserRole.CLIENT].id
    client_headers = auth_headers(UserRole.CLIENT)
    provider_headers = auth_headers(UserRole.PROVIDER)
    admin_headers = auth_headers(UserRole.ADMIN)
    goal_url = f"/clients/{client_id}/goals"
    goal_payload = {
        "daily_calorie_target": 2000,
        "daily_protein_target_g": 120,
    }

    assert database_client.get(goal_url).status_code == 401
    assert database_client.get(goal_url, headers=client_headers).status_code == 404
    forbidden_write = database_client.put(
        goal_url,
        json=goal_payload,
        headers=client_headers,
    )
    assert forbidden_write.status_code == 403

    assignment = database_client.post(
        f"/providers/{database_test_users[UserRole.PROVIDER].id}/clients",
        json={"client_id": client_id},
        headers=admin_headers,
    )
    assert assignment.status_code == 201

    created = database_client.put(
        goal_url,
        json=goal_payload,
        headers=provider_headers,
    )
    assert created.status_code == 200
    assert created.json()["client_id"] == client_id
    assert Decimal(created.json()["daily_calorie_target"]) == Decimal("2000.00")

    read = database_client.get(goal_url, headers=client_headers)
    assert read.status_code == 200
    assert Decimal(read.json()["daily_protein_target_g"]) == Decimal("120.00")

    updated = database_client.put(
        goal_url,
        json={**goal_payload, "daily_calorie_target": 2200},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert Decimal(updated.json()["daily_calorie_target"]) == Decimal("2200.00")

    invalid = database_client.put(
        goal_url,
        json={**goal_payload, "daily_protein_target_g": 0},
        headers=provider_headers,
    )
    assert invalid.status_code == 422
    assert (
        database_client.get(
            "/clients/99999/goals",
            headers=admin_headers,
        ).status_code
        == 404
    )
