from datetime import date, timedelta
from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from app.auth.users import UserRole

pytestmark = pytest.mark.integration

FOOD = {
    "name": "Test banana",
    "serving_size": "1 medium",
    "calories_per_serving": 105,
    "protein_g": 1.3,
    "carbs_g": 27,
    "fat_g": 0.4,
}


def test_meal_and_item_routes_cover_visibility_transitions_and_conflicts(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    client_id = database_test_users[UserRole.CLIENT].id
    provider_id = database_test_users[UserRole.PROVIDER].id
    client_headers = auth_headers(UserRole.CLIENT)
    provider_headers = auth_headers(UserRole.PROVIDER)
    admin_headers = auth_headers(UserRole.ADMIN)

    assigned = database_client.post(
        f"/providers/{provider_id}/clients",
        json={"client_id": client_id},
        headers=admin_headers,
    )
    assert assigned.status_code == 201

    today = date.today()
    plan = database_client.post(
        "/meal-plans",
        json={
            "client_id": client_id,
            "start_date": (today - timedelta(days=1)).isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
            "is_active": True,
        },
        headers=provider_headers,
    )
    assert plan.status_code == 201
    plan_id = plan.json()["id"]

    food = database_client.post("/foods", json=FOOD, headers=provider_headers)
    assert food.status_code == 201
    food_id = food.json()["id"]

    meal_payload = {"meal_date": today.isoformat(), "meal_type": "lunch"}
    meal = database_client.post(
        f"/meal-plans/{plan_id}/meals",
        json=meal_payload,
        headers=provider_headers,
    )
    assert meal.status_code == 201
    meal_id = meal.json()["id"]
    assert meal.json()["status"] == "planned"

    duplicate = database_client.post(
        f"/meal-plans/{plan_id}/meals",
        json=meal_payload,
        headers=provider_headers,
    )
    assert duplicate.status_code == 409

    assert (
        database_client.get(
            f"/meals/{meal_id}",
            headers=client_headers,
        ).status_code
        == 200
    )
    assert (
        database_client.get(
            f"/meals/{meal_id}",
            headers=auth_headers(UserRole.ADMIN),
        ).status_code
        == 200
    )
    assert (
        database_client.get(
            "/meals",
            headers=client_headers,
        ).json()[0]["id"]
        == meal_id
    )

    item = database_client.post(
        f"/meals/{meal_id}/items",
        json={"food_id": food_id, "servings": 1.5},
        headers=provider_headers,
    )
    assert item.status_code == 201
    item_id = item.json()["id"]
    updated_item = database_client.put(
        f"/meals/{meal_id}/items/{item_id}",
        json={"food_id": food_id, "servings": 2},
        headers=provider_headers,
    )
    assert updated_item.status_code == 200
    assert Decimal(updated_item.json()["servings"]) == Decimal("2.000")

    eaten = database_client.patch(
        f"/meals/{meal_id}/eaten",
        headers=client_headers,
    )
    assert eaten.status_code == 200
    assert eaten.json()["status"] == "eaten"
    assert (
        database_client.patch(
            f"/meals/{meal_id}/skipped",
            headers=client_headers,
        ).status_code
        == 409
    )
    assert (
        database_client.delete(
            f"/meals/{meal_id}/items/{item_id}",
            headers=provider_headers,
        ).status_code
        == 409
    )
    assert (
        database_client.delete(
            f"/meals/{meal_id}",
            headers=provider_headers,
        ).status_code
        == 409
    )

    future_meal = database_client.post(
        f"/meal-plans/{plan_id}/meals",
        json={
            "meal_date": (today + timedelta(days=1)).isoformat(),
            "meal_type": "dinner",
        },
        headers=provider_headers,
    )
    assert future_meal.status_code == 201
    assert (
        database_client.patch(
            f"/meals/{future_meal.json()['id']}/eaten",
            headers=client_headers,
        ).status_code
        == 409
    )


def test_meal_routes_return_not_found_for_missing_meals_and_items(
    database_client: TestClient,
    auth_headers,
) -> None:
    headers = auth_headers(UserRole.ADMIN)
    assert database_client.get("/meals/99999", headers=headers).status_code == 404
    assert (
        database_client.post(
            "/meal-plans/99999/meals",
            json={"meal_date": date.today().isoformat(), "meal_type": "lunch"},
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        database_client.post(
            "/meals/99999/items",
            json={"food_id": 1, "servings": 1},
            headers=headers,
        ).status_code
        == 404
    )


def test_meal_routes_reject_invalid_payload_and_provider_status_changes(
    database_client: TestClient,
    auth_headers,
    database_test_users,
) -> None:
    admin_headers = auth_headers(UserRole.ADMIN)
    client_id = database_test_users[UserRole.CLIENT].id
    today = date.today()
    plan = database_client.post(
        "/meal-plans",
        json={
            "client_id": client_id,
            "start_date": (today - timedelta(days=1)).isoformat(),
            "end_date": (today + timedelta(days=10)).isoformat(),
        },
        headers=admin_headers,
    )
    assert plan.status_code == 201
    invalid = database_client.post(
        f"/meal-plans/{plan.json()['id']}/meals",
        json={"meal_date": today.isoformat(), "meal_type": "brunch"},
        headers=admin_headers,
    )
    assert invalid.status_code == 422

    meal = database_client.post(
        f"/meal-plans/{plan.json()['id']}/meals",
        json={"meal_date": today.isoformat(), "meal_type": "breakfast"},
        headers=admin_headers,
    )
    assert meal.status_code == 201
    assert (
        database_client.patch(
            f"/meals/{meal.json()['id']}/eaten",
            headers=auth_headers(UserRole.PROVIDER),
        ).status_code
        == 403
    )
