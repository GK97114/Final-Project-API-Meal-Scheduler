from datetime import date, timedelta

import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration

FOOD = {
    "name": "Rolled oats",
    "brand": "Test Foods",
    "serving_size": "40 g",
    "calories_per_serving": 150,
    "protein_g": 5,
    "carbs_g": 27,
    "fat_g": 3,
}


def test_food_routes_enforce_auth_and_provider_or_admin_access(
    database_client: TestClient,
    auth_headers,
) -> None:
    assert database_client.get("/foods").status_code == 401
    assert (
        database_client.post(
            "/foods",
            json=FOOD,
            headers=auth_headers(UserRole.CLIENT),
        ).status_code
        == 403
    )

    created = database_client.post(
        "/foods",
        json=FOOD,
        headers=auth_headers(UserRole.PROVIDER),
    )
    assert created.status_code == 201
    food_id = created.json()["id"]

    listed = database_client.get("/foods", headers=auth_headers(UserRole.CLIENT))
    assert listed.status_code == 200
    assert [food["id"] for food in listed.json()] == [food_id]

    updated = database_client.put(
        f"/foods/{food_id}",
        json={**FOOD, "name": "Steel-cut oats"},
        headers=auth_headers(UserRole.ADMIN),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Steel-cut oats"

    deleted = database_client.delete(
        f"/foods/{food_id}",
        headers=auth_headers(UserRole.PROVIDER),
    )
    assert deleted.status_code == 204
    assert (
        database_client.get(
            f"/foods/{food_id}",
            headers=auth_headers(UserRole.CLIENT),
        ).status_code
        == 404
    )


def test_food_route_validation_missing_resource_and_in_use_conflict(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    provider_headers = auth_headers(UserRole.PROVIDER)
    admin_headers = auth_headers(UserRole.ADMIN)
    invalid = database_client.post(
        "/foods",
        json={**FOOD, "calories_per_serving": -1},
        headers=provider_headers,
    )
    assert invalid.status_code == 422

    assert (
        database_client.get("/foods/99999", headers=provider_headers).status_code == 404
    )

    food = database_client.post("/foods", json=FOOD, headers=provider_headers).json()
    today = date.today()
    client_id = database_test_users[UserRole.CLIENT].id
    plan = database_client.post(
        "/meal-plans",
        json={
            "client_id": client_id,
            "start_date": (today - timedelta(days=1)).isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
        headers=admin_headers,
    )
    assert plan.status_code == 201
    meal = database_client.post(
        f"/meal-plans/{plan.json()['id']}/meals",
        json={"meal_date": today.isoformat(), "meal_type": "lunch"},
        headers=admin_headers,
    )
    assert meal.status_code == 201
    item = database_client.post(
        f"/meals/{meal.json()['id']}/items",
        json={"food_id": food["id"], "servings": 1},
        headers=admin_headers,
    )
    assert item.status_code == 201

    in_use = database_client.delete(
        f"/foods/{food['id']}",
        headers=provider_headers,
    )
    assert in_use.status_code == 409
    assert "detail" in in_use.json()
