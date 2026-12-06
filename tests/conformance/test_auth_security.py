"""Authentication and authorization conformance checks."""

from collections.abc import Generator
from datetime import UTC, date, datetime, timedelta

import pytest
from starlette.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.models.enums import Role
from app.models.user import User

pytestmark = pytest.mark.conformance

TOKENS = {
    "client": "conformance-client-token",
    "provider": "conformance-provider-token",
    "admin": "conformance-admin-token",
}
HEADERS = {role: {"Authorization": f"Bearer {token}"} for role, token in TOKENS.items()}
PROTECTED_GET_ROUTES = (
    "/users",
    "/users/1",
    "/foods",
    "/foods/1",
    "/clients/1/goals",
    "/meal-plans",
    "/meal-plans/1",
    "/meals",
    "/meals/1",
    "/providers/2/clients",
)


@pytest.fixture
def authenticated_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    """Run the in-memory app with persisted role actors and static bearer tokens."""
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


def _food_payload(name: str) -> dict[str, object]:
    return {
        "name": name,
        "serving_size": "1 serving",
        "calories_per_serving": 150,
        "protein_g": 5,
        "carbs_g": 27,
        "fat_g": 3,
    }


def test_openapi_publishes_bearer_auth_for_protected_operations(
    authenticated_client: TestClient,
) -> None:
    """Require a bearer scheme and a documented 401 on every protected operation."""
    response = authenticated_client.get("/openapi.json")
    assert response.status_code == 200
    document = response.json()

    assert document["components"]["securitySchemes"]["BearerAuth"] == {
        "type": "http",
        "scheme": "bearer",
    }
    for path, path_item in document["paths"].items():
        for method in ("get", "post", "put", "patch", "delete"):
            if method not in path_item:
                continue
            operation = path_item[method]
            if path == "/health":
                assert "security" not in operation
                continue
            assert operation["security"] == [{"BearerAuth": []}], (method, path)
            assert "401" in operation["responses"], (method, path)


def test_protected_read_routes_reject_missing_invalid_and_wrong_scheme_tokens(
    authenticated_client: TestClient,
) -> None:
    """Require a valid Bearer token before processing every protected GET route."""
    invalid_credentials = (
        None,
        {"Authorization": "Bearer invalid-conformance-token"},
        {"Authorization": "Basic invalid-conformance-token"},
    )
    for route in PROTECTED_GET_ROUTES:
        for headers in invalid_credentials:
            request_options = {} if headers is None else {"headers": headers}
            response = authenticated_client.get(route, **request_options)
            assert response.status_code == 401, (route, headers)
            assert response.headers["www-authenticate"] == "Bearer"


def test_role_tokens_and_user_management_permissions(
    authenticated_client: TestClient,
) -> None:
    """Accept all configured roles while restricting user management to admins."""
    for headers in HEADERS.values():
        assert authenticated_client.get("/foods", headers=headers).status_code == 200

    assert (
        authenticated_client.get("/users", headers=HEADERS["admin"]).status_code == 200
    )
    for role in ("client", "provider"):
        assert (
            authenticated_client.get("/users", headers=HEADERS[role]).status_code == 403
        )

    assert (
        authenticated_client.get("/users/1", headers=HEADERS["client"]).status_code
        == 200
    )
    assert (
        authenticated_client.get("/users/2", headers=HEADERS["provider"]).status_code
        == 200
    )
    assert (
        authenticated_client.get("/users/1", headers=HEADERS["provider"]).status_code
        == 404
    )
    assert (
        authenticated_client.get("/users/2", headers=HEADERS["client"]).status_code
        == 404
    )

    new_user = {"email": "conformance-user@example.com", "full_name": "New User"}
    for role in ("client", "provider"):
        assert (
            authenticated_client.post(
                "/users",
                headers=HEADERS[role],
                json=new_user,
            ).status_code
            == 403
        )

    created = authenticated_client.post(
        "/users",
        headers=HEADERS["admin"],
        json=new_user,
    )
    assert created.status_code == 201
    user_id = created.json()["id"]
    update = {"email": "updated-user@example.com", "full_name": "Updated User"}
    for role in ("client", "provider"):
        assert (
            authenticated_client.put(
                f"/users/{user_id}",
                headers=HEADERS[role],
                json=update,
            ).status_code
            == 403
        )
        assert (
            authenticated_client.delete(
                f"/users/{user_id}",
                headers=HEADERS[role],
            ).status_code
            == 403
        )

    assert (
        authenticated_client.put(
            f"/users/{user_id}",
            headers=HEADERS["admin"],
            json=update,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.delete(
            f"/users/{user_id}",
            headers=HEADERS["admin"],
        ).status_code
        == 204
    )


def test_provider_client_assignments_are_admin_managed(
    authenticated_client: TestClient,
) -> None:
    """Restrict assignment changes to admins and listing to providers/admins."""
    for role in ("client", "provider"):
        assert (
            authenticated_client.post(
                "/providers/2/clients",
                headers=HEADERS[role],
                json={"client_id": 4},
            ).status_code
            == 403
        )

    created = authenticated_client.post(
        "/providers/2/clients",
        headers=HEADERS["admin"],
        json={"client_id": 4},
    )
    assert created.status_code == 201

    assert (
        authenticated_client.get(
            "/providers/2/clients",
            headers=HEADERS["client"],
        ).status_code
        == 403
    )
    for role in ("provider", "admin"):
        assert (
            authenticated_client.get(
                "/providers/2/clients",
                headers=HEADERS[role],
            ).status_code
            == 200
        )


def test_food_and_client_resource_permissions(
    authenticated_client: TestClient,
) -> None:
    """Restrict food CRUD and client planning data to their authorized roles."""
    provider_food = authenticated_client.post(
        "/foods",
        headers=HEADERS["provider"],
        json=_food_payload("Provider Food"),
    )
    admin_food = authenticated_client.post(
        "/foods",
        headers=HEADERS["admin"],
        json=_food_payload("Admin Food"),
    )
    assert provider_food.status_code == 201
    assert admin_food.status_code == 201
    provider_food_id = provider_food.json()["id"]
    admin_food_id = admin_food.json()["id"]

    assert (
        authenticated_client.post(
            "/foods",
            headers=HEADERS["client"],
            json=_food_payload("Client Food"),
        ).status_code
        == 403
    )
    updated_food = _food_payload("Updated Food")
    assert (
        authenticated_client.put(
            f"/foods/{provider_food_id}",
            headers=HEADERS["client"],
            json=updated_food,
        ).status_code
        == 403
    )
    assert (
        authenticated_client.put(
            f"/foods/{provider_food_id}",
            headers=HEADERS["provider"],
            json=updated_food,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.put(
            f"/foods/{admin_food_id}",
            headers=HEADERS["admin"],
            json=updated_food,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.delete(
            f"/foods/{provider_food_id}",
            headers=HEADERS["client"],
        ).status_code
        == 403
    )
    assert (
        authenticated_client.delete(
            f"/foods/{provider_food_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 204
    )
    assert (
        authenticated_client.delete(
            f"/foods/{admin_food_id}",
            headers=HEADERS["admin"],
        ).status_code
        == 204
    )

    goal_payload = {
        "daily_calorie_target": 2000,
        "daily_protein_target_g": 120,
    }
    assert (
        authenticated_client.put(
            "/clients/1/goals",
            headers=HEADERS["client"],
            json=goal_payload,
        ).status_code
        == 403
    )
    for role in ("provider", "admin", "client"):
        if role == "client":
            continue
        assert (
            authenticated_client.put(
                "/clients/1/goals",
                headers=HEADERS[role],
                json=goal_payload,
            ).status_code
            == 200
        )
    for role, headers in HEADERS.items():
        assert (
            authenticated_client.get(
                "/clients/1/goals",
                headers=headers,
            ).status_code
            == 200
        )


def test_plan_and_meal_permissions_respect_role_and_ownership(
    authenticated_client: TestClient,
) -> None:
    """Allow assigned providers/admins to manage plans while clients manage status."""
    today = date.today()
    start_date = today - timedelta(days=1)
    end_date = today + timedelta(days=30)

    def plan_payload(client_id: int) -> dict[str, object]:
        return {
            "client_id": client_id,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "is_active": True,
        }

    provider_plan = authenticated_client.post(
        "/meal-plans",
        headers=HEADERS["provider"],
        json=plan_payload(1),
    )
    admin_plan = authenticated_client.post(
        "/meal-plans",
        headers=HEADERS["admin"],
        json=plan_payload(4),
    )
    assert provider_plan.status_code == 201
    assert admin_plan.status_code == 201
    provider_plan_id = provider_plan.json()["id"]
    admin_plan_id = admin_plan.json()["id"]

    assert (
        authenticated_client.post(
            "/meal-plans",
            headers=HEADERS["client"],
            json=plan_payload(1),
        ).status_code
        == 403
    )
    assert (
        authenticated_client.get(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["client"],
        ).status_code
        == 200
    )
    assert (
        authenticated_client.get(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 200
    )
    assert (
        authenticated_client.get(
            f"/meal-plans/{admin_plan_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 404
    )

    plan_update = {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "is_active": False,
    }
    assert (
        authenticated_client.put(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["client"],
            json=plan_update,
        ).status_code
        == 403
    )
    assert (
        authenticated_client.put(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["provider"],
            json=plan_update,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.put(
            f"/meal-plans/{admin_plan_id}",
            headers=HEADERS["admin"],
            json=plan_update,
        ).status_code
        == 200
    )

    provider_meal = authenticated_client.post(
        f"/meal-plans/{provider_plan_id}/meals",
        headers=HEADERS["provider"],
        json={"meal_date": today.isoformat(), "meal_type": "breakfast"},
    )
    admin_meal = authenticated_client.post(
        f"/meal-plans/{admin_plan_id}/meals",
        headers=HEADERS["admin"],
        json={"meal_date": today.isoformat(), "meal_type": "breakfast"},
    )
    assert provider_meal.status_code == 201
    assert admin_meal.status_code == 201
    provider_meal_id = provider_meal.json()["id"]
    admin_meal_id = admin_meal.json()["id"]

    food = authenticated_client.post(
        "/foods",
        headers=HEADERS["provider"],
        json=_food_payload("Meal food"),
    )
    assert food.status_code == 201
    food_id = food.json()["id"]

    assert (
        authenticated_client.post(
            f"/meals/{provider_meal_id}/items",
            headers=HEADERS["client"],
            json={"food_id": food_id, "servings": 1},
        ).status_code
        == 403
    )
    provider_item = authenticated_client.post(
        f"/meals/{provider_meal_id}/items",
        headers=HEADERS["provider"],
        json={"food_id": food_id, "servings": 1},
    )
    admin_item = authenticated_client.post(
        f"/meals/{provider_meal_id}/items",
        headers=HEADERS["admin"],
        json={"food_id": food_id, "servings": 2},
    )
    assert provider_item.status_code == 201
    assert admin_item.status_code == 201
    provider_item_id = provider_item.json()["id"]
    admin_item_id = admin_item.json()["id"]

    item_update = {"food_id": food_id, "servings": 3}
    assert (
        authenticated_client.put(
            f"/meals/{provider_meal_id}/items/{provider_item_id}",
            headers=HEADERS["client"],
            json=item_update,
        ).status_code
        == 403
    )
    assert (
        authenticated_client.put(
            f"/meals/{provider_meal_id}/items/{provider_item_id}",
            headers=HEADERS["provider"],
            json=item_update,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.put(
            f"/meals/{provider_meal_id}/items/{admin_item_id}",
            headers=HEADERS["admin"],
            json=item_update,
        ).status_code
        == 200
    )
    assert (
        authenticated_client.delete(
            f"/meals/{provider_meal_id}/items/{provider_item_id}",
            headers=HEADERS["client"],
        ).status_code
        == 403
    )
    assert (
        authenticated_client.delete(
            f"/meals/{provider_meal_id}/items/{provider_item_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 204
    )
    assert (
        authenticated_client.delete(
            f"/meals/{provider_meal_id}/items/{admin_item_id}",
            headers=HEADERS["admin"],
        ).status_code
        == 204
    )

    assert (
        authenticated_client.post(
            f"/meal-plans/{provider_plan_id}/meals",
            headers=HEADERS["client"],
            json={"meal_date": today.isoformat(), "meal_type": "lunch"},
        ).status_code
        == 403
    )
    assert (
        authenticated_client.get(
            f"/meals/{provider_meal_id}",
            headers=HEADERS["client"],
        ).status_code
        == 200
    )
    assert (
        authenticated_client.get(
            f"/meals/{provider_meal_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 200
    )
    assert (
        authenticated_client.get(
            f"/meals/{provider_meal_id}",
            headers=HEADERS["admin"],
        ).status_code
        == 200
    )

    assert (
        authenticated_client.patch(
            f"/meals/{provider_meal_id}/eaten",
            headers=HEADERS["provider"],
        ).status_code
        == 403
    )
    assert (
        authenticated_client.patch(
            f"/meals/{provider_meal_id}/eaten",
            headers=HEADERS["client"],
        ).status_code
        == 200
    )
    assert (
        authenticated_client.patch(
            f"/meals/{admin_meal_id}/skipped",
            headers=HEADERS["admin"],
        ).status_code
        == 200
    )

    assert (
        authenticated_client.delete(
            f"/meals/{provider_meal_id}",
            headers=HEADERS["client"],
        ).status_code
        == 403
    )
    assert (
        authenticated_client.delete(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["client"],
        ).status_code
        == 403
    )
    assert (
        authenticated_client.delete(
            f"/meal-plans/{provider_plan_id}",
            headers=HEADERS["provider"],
        ).status_code
        == 409
    )
