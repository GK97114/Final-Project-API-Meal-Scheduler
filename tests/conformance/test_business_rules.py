"""HTTP conformance checks for API business rules and data integrity."""

from collections.abc import Generator
from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import Response
from starlette.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.models.enums import Role
from app.models.user import User

pytestmark = pytest.mark.conformance

TOKENS = {
    "client": "conformance-business-client-token",
    "provider": "conformance-business-provider-token",
    "admin": "conformance-business-admin-token",
}
HEADERS = {role: {"Authorization": f"Bearer {token}"} for role, token in TOKENS.items()}


@pytest.fixture
def business_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    """Run the in-memory app with test users and one provider-client assignment."""
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    for role, token in TOKENS.items():
        env_role = "CLIENT" if role == "client" else role.upper()
        monkeypatch.setenv(f"{env_role}_TEST_TOKEN", token)
    monkeypatch.setenv("CLIENT_TEST_USER_ID", "1")
    monkeypatch.setenv("PROVIDER_TEST_USER_ID", "2")
    monkeypatch.setenv("ADMIN_TEST_USER_ID", "3")

    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            store = client.app.state.user_service.store
            now = datetime.now(UTC)
            actors = (
                (1, "client@example.com", "Client", Role.CLIENT),
                (2, "provider@example.com", "Provider", Role.PROVIDER),
                (3, "admin@example.com", "Admin", Role.ADMIN),
                (4, "other-client@example.com", "Other Client", Role.CLIENT),
            )
            with store.lock:
                for user_id, email, full_name, role in actors:
                    store.users[user_id] = User(
                        id=user_id,
                        email=email,
                        full_name=full_name,
                        role=role,
                        created_at=now,
                        updated_at=now,
                    )

            assignment = client.post(
                "/providers/2/clients",
                headers=HEADERS["admin"],
                json={"client_id": 1},
            )
            assert assignment.status_code == 201
            yield client
    finally:
        get_settings.cache_clear()


def _assert_error(response: Response, expected_status: int) -> None:
    assert response.status_code == expected_status
    body = response.json()
    assert isinstance(body.get("detail"), str)
    assert body["detail"]


def _food_payload(name: str = "Test Food") -> dict[str, object]:
    return {
        "name": name,
        "serving_size": "1 serving",
        "calories_per_serving": 150,
        "protein_g": 5,
        "carbs_g": 27,
        "fat_g": 3,
    }


def _create_food(client: TestClient) -> int:
    response = client.post(
        "/foods",
        headers=HEADERS["provider"],
        json=_food_payload(),
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_plan(
    client: TestClient,
    *,
    client_id: int = 1,
    start_date: date | None = None,
    end_date: date | None = None,
    is_active: bool = False,
) -> int:
    today = date.today()
    response = client.post(
        "/meal-plans",
        headers=HEADERS["provider"] if client_id == 1 else HEADERS["admin"],
        json={
            "client_id": client_id,
            "start_date": (start_date or today - timedelta(days=1)).isoformat(),
            "end_date": (end_date or today + timedelta(days=30)).isoformat(),
            "is_active": is_active,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_meal(
    client: TestClient,
    meal_plan_id: int,
    *,
    meal_date: date,
    meal_type: str = "breakfast",
) -> int:
    response = client.post(
        f"/meal-plans/{meal_plan_id}/meals",
        headers=HEADERS["provider"],
        json={"meal_date": meal_date.isoformat(), "meal_type": meal_type},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_duplicate_users_and_assignments_return_conflicts(
    business_client: TestClient,
) -> None:
    """Enforce case-insensitive email uniqueness and assignment uniqueness."""
    created_user = business_client.post(
        "/users",
        headers=HEADERS["admin"],
        json={"email": "duplicate@example.com", "full_name": "First User"},
    )
    assert created_user.status_code == 201

    duplicate_user = business_client.post(
        "/users",
        headers=HEADERS["admin"],
        json={"email": "DUPLICATE@example.com", "full_name": "Second User"},
    )
    _assert_error(duplicate_user, 409)

    duplicate_assignment = business_client.post(
        "/providers/2/clients",
        headers=HEADERS["admin"],
        json={"client_id": 1},
    )
    _assert_error(duplicate_assignment, 409)


def test_missing_resources_and_cross_meal_items_return_not_found(
    business_client: TestClient,
) -> None:
    """Return 404 for missing records and items belonging to a different meal."""
    missing_resource_routes = (
        "/users/999",
        "/foods/999",
        "/clients/999/goals",
        "/meal-plans/999",
        "/meals/999",
        "/providers/999/clients",
    )
    for route in missing_resource_routes:
        _assert_error(
            business_client.get(route, headers=HEADERS["admin"]),
            404,
        )

    today = date.today()
    plan_id = _create_plan(business_client)
    food_id = _create_food(business_client)
    first_meal_id = _create_meal(business_client, plan_id, meal_date=today)
    second_meal_id = _create_meal(
        business_client,
        plan_id,
        meal_date=today,
        meal_type="lunch",
    )
    item = business_client.post(
        f"/meals/{first_meal_id}/items",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 1},
    )
    assert item.status_code == 201

    mismatched_item = business_client.put(
        f"/meals/{second_meal_id}/items/{item.json()['id']}",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 2},
    )
    _assert_error(mismatched_item, 404)


def test_referenced_records_cannot_be_deleted(
    business_client: TestClient,
) -> None:
    """Preserve users, foods, and plans while other stored records reference them."""
    user_in_use = business_client.delete("/users/1", headers=HEADERS["admin"])
    _assert_error(user_in_use, 409)

    plan_id = _create_plan(business_client)
    food_id = _create_food(business_client)
    meal_id = _create_meal(
        business_client,
        plan_id,
        meal_date=date.today(),
    )
    item = business_client.post(
        f"/meals/{meal_id}/items",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 1},
    )
    assert item.status_code == 201

    food_in_use = business_client.delete(
        f"/foods/{food_id}",
        headers=HEADERS["provider"],
    )
    _assert_error(food_in_use, 409)

    plan_not_empty = business_client.delete(
        f"/meal-plans/{plan_id}",
        headers=HEADERS["provider"],
    )
    _assert_error(plan_not_empty, 409)


def test_active_plans_and_scheduled_meals_obey_plan_boundaries(
    business_client: TestClient,
) -> None:
    """Prevent concurrent active plans and date changes that exclude scheduled meals."""
    today = date.today()
    end_date = today + timedelta(days=30)
    plan_id = _create_plan(
        business_client,
        start_date=today,
        end_date=end_date,
        is_active=True,
    )

    duplicate_active_plan = business_client.post(
        "/meal-plans",
        headers=HEADERS["provider"],
        json={
            "client_id": 1,
            "start_date": today.isoformat(),
            "end_date": end_date.isoformat(),
            "is_active": True,
        },
    )
    _assert_error(duplicate_active_plan, 409)

    outside_plan = business_client.post(
        f"/meal-plans/{plan_id}/meals",
        headers=HEADERS["provider"],
        json={
            "meal_date": (today - timedelta(days=2)).isoformat(),
            "meal_type": "breakfast",
        },
    )
    _assert_error(outside_plan, 409)

    meal_id = _create_meal(business_client, plan_id, meal_date=today)
    excluded_date_update = business_client.put(
        f"/meal-plans/{plan_id}",
        headers=HEADERS["provider"],
        json={
            "start_date": (today + timedelta(days=1)).isoformat(),
            "end_date": end_date.isoformat(),
            "is_active": False,
        },
    )
    _assert_error(excluded_date_update, 409)

    duplicate_slot = business_client.post(
        f"/meal-plans/{plan_id}/meals",
        headers=HEADERS["provider"],
        json={"meal_date": today.isoformat(), "meal_type": "breakfast"},
    )
    _assert_error(duplicate_slot, 409)
    assert (
        business_client.get(
            f"/meals/{meal_id}",
            headers=HEADERS["client"],
        ).status_code
        == 200
    )


def test_finalized_meals_reject_invalid_status_and_item_mutations(
    business_client: TestClient,
) -> None:
    """Enforce future-meal status rules and make finalized meal contents immutable."""
    today = date.today()
    plan_id = _create_plan(
        business_client,
        start_date=today,
        end_date=today + timedelta(days=30),
    )
    food_id = _create_food(business_client)
    future_meal_id = _create_meal(
        business_client,
        plan_id,
        meal_date=today + timedelta(days=1),
    )
    item = business_client.post(
        f"/meals/{future_meal_id}/items",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 1},
    )
    assert item.status_code == 201
    item_id = item.json()["id"]

    future_eaten = business_client.patch(
        f"/meals/{future_meal_id}/eaten",
        headers=HEADERS["client"],
    )
    _assert_error(future_eaten, 409)

    skipped = business_client.patch(
        f"/meals/{future_meal_id}/skipped",
        headers=HEADERS["client"],
    )
    assert skipped.status_code == 200

    invalid_transition = business_client.patch(
        f"/meals/{future_meal_id}/eaten",
        headers=HEADERS["client"],
    )
    _assert_error(invalid_transition, 409)

    item_update = business_client.put(
        f"/meals/{future_meal_id}/items/{item_id}",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 2},
    )
    _assert_error(item_update, 409)

    item_delete = business_client.delete(
        f"/meals/{future_meal_id}/items/{item_id}",
        headers=HEADERS["admin"],
    )
    _assert_error(item_delete, 409)
