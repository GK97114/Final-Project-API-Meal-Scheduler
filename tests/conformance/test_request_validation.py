"""HTTP conformance checks for invalid request bodies and path parameters."""

from collections.abc import Generator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from starlette.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.models.enums import Role
from app.models.user import User

pytestmark = pytest.mark.conformance

ADMIN_TOKEN = "conformance-validation-admin-token"
ADMIN_HEADERS = {"Authorization": f"Bearer {ADMIN_TOKEN}"}

INVALID_REQUEST_CASES = (
    pytest.param(
        "POST",
        "/users",
        {"email": "not-an-email", "full_name": "Valid Name"},
        ("body", "email"),
        id="invalid-email",
    ),
    pytest.param(
        "POST",
        "/users",
        {
            "email": "valid@example.com",
            "full_name": "Valid Name",
            "role": "admin",
        },
        ("body", "role"),
        id="forbidden-extra-field",
    ),
    pytest.param(
        "POST",
        "/users",
        {"email": "valid@example.com"},
        ("body", "full_name"),
        id="missing-user-name",
    ),
    pytest.param(
        "PUT",
        "/users/3",
        {"email": "valid@example.com", "full_name": ""},
        ("body", "full_name"),
        id="empty-user-name",
    ),
    pytest.param(
        "PUT",
        "/users/3",
        {"email": "valid@example.com", "full_name": "x" * 121},
        ("body", "full_name"),
        id="long-user-name",
    ),
    pytest.param(
        "POST",
        "/foods",
        {
            "name": "x" * 121,
            "serving_size": "1 serving",
            "calories_per_serving": 150,
            "protein_g": 5,
            "carbs_g": 27,
            "fat_g": 3,
        },
        ("body", "name"),
        id="food-name-over-maximum-length",
    ),
    pytest.param(
        "POST",
        "/foods",
        {
            "name": "Food",
            "brand": "x" * 121,
            "serving_size": "1 serving",
            "calories_per_serving": 150,
            "protein_g": 5,
            "carbs_g": 27,
            "fat_g": 3,
        },
        ("body", "brand"),
        id="food-brand-over-maximum-length",
    ),
    pytest.param(
        "POST",
        "/foods",
        {
            "name": "Food",
            "serving_size": "x" * 121,
            "calories_per_serving": 150,
            "protein_g": 5,
            "carbs_g": 27,
            "fat_g": 3,
        },
        ("body", "serving_size"),
        id="food-serving-size-over-maximum-length",
    ),
    pytest.param(
        "POST",
        "/foods",
        {
            "name": "Food",
            "serving_size": "",
            "calories_per_serving": 150,
            "protein_g": 5,
            "carbs_g": 27,
            "fat_g": 3,
        },
        ("body", "serving_size"),
        id="empty-food-serving-size",
    ),
    pytest.param(
        "PUT",
        "/foods/1",
        {
            "name": "",
            "serving_size": "1 serving",
            "calories_per_serving": 150,
            "protein_g": 5,
            "carbs_g": 27,
            "fat_g": 3,
        },
        ("body", "name"),
        id="empty-food-name",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 0, "daily_protein_target_g": 120},
        ("body", "daily_calorie_target"),
        id="nonpositive-calorie-goal",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 2000.123, "daily_protein_target_g": 120},
        ("body", "daily_calorie_target"),
        id="goal-over-maximum-decimal-places",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 100000000, "daily_protein_target_g": 120},
        ("body", "daily_calorie_target"),
        id="goal-over-maximum-digits",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 2000, "daily_protein_target_g": 0},
        ("body", "daily_protein_target_g"),
        id="nonpositive-protein-goal",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 2000, "daily_protein_target_g": 120.123},
        ("body", "daily_protein_target_g"),
        id="protein-goal-over-maximum-decimal-places",
    ),
    pytest.param(
        "PUT",
        "/clients/1/goals",
        {"daily_calorie_target": 2000, "daily_protein_target_g": 10000000},
        ("body", "daily_protein_target_g"),
        id="protein-goal-over-maximum-digits",
    ),
    pytest.param(
        "POST",
        "/meal-plans",
        {
            "client_id": 1,
            "start_date": "2030-02-02",
            "end_date": "2030-02-01",
            "is_active": True,
        },
        ("body",),
        id="reversed-meal-plan-dates",
    ),
    pytest.param(
        "POST",
        "/meal-plans",
        {
            "client_id": 0,
            "start_date": "2030-02-01",
            "end_date": "2030-02-28",
            "is_active": True,
        },
        ("body", "client_id"),
        id="nonpositive-meal-plan-client-id",
    ),
    pytest.param(
        "POST",
        "/meal-plans",
        {
            "client_id": 1,
            "start_date": "not-a-date",
            "end_date": "2030-02-28",
            "is_active": True,
        },
        ("body", "start_date"),
        id="invalid-meal-plan-start-date",
    ),
    pytest.param(
        "PUT",
        "/meal-plans/1",
        {
            "start_date": "2030-02-01",
            "end_date": "2030-02-28",
            "is_active": "not-a-boolean",
        },
        ("body", "is_active"),
        id="invalid-meal-plan-active-flag",
    ),
    pytest.param(
        "PUT",
        "/meal-plans/1",
        {"start_date": "2030-02-01", "end_date": "2030-02-28"},
        ("body", "is_active"),
        id="missing-meal-plan-active-flag",
    ),
    pytest.param(
        "POST",
        "/meal-plans/1/meals",
        {"meal_date": "not-a-date", "meal_type": "breakfast"},
        ("body", "meal_date"),
        id="invalid-meal-date",
    ),
    pytest.param(
        "POST",
        "/meal-plans/1/meals",
        {"meal_date": "2030-01-01", "meal_type": "brunch"},
        ("body", "meal_type"),
        id="invalid-meal-type",
    ),
    pytest.param(
        "POST",
        "/meal-plans/1/meals",
        {"meal_date": "2030-01-01"},
        ("body", "meal_type"),
        id="missing-meal-type",
    ),
    pytest.param(
        "POST",
        "/meals/1/items",
        {"food_id": 1, "servings": 0},
        ("body", "servings"),
        id="nonpositive-servings",
    ),
    pytest.param(
        "PUT",
        "/meals/1/items/1",
        {"food_id": 0, "servings": 1},
        ("body", "food_id"),
        id="nonpositive-food-id",
    ),
    pytest.param(
        "POST",
        "/meals/1/items",
        {"food_id": 1, "servings": 1.2345},
        ("body", "servings"),
        id="servings-over-maximum-decimal-places",
    ),
    pytest.param(
        "POST",
        "/meals/1/items",
        {"food_id": 1, "servings": 100000.000},
        ("body", "servings"),
        id="servings-over-maximum-digits",
    ),
    pytest.param(
        "POST",
        "/providers/2/clients",
        {"client_id": 0},
        ("body", "client_id"),
        id="nonpositive-client-id",
    ),
)

FOOD_NUMERIC_INVALID_CASES = (
    pytest.param("calories_per_serving", -1, id="calories-negative"),
    pytest.param("protein_g", -1, id="protein-negative"),
    pytest.param("carbs_g", -1, id="carbs-negative"),
    pytest.param("fat_g", -1, id="fat-negative"),
    pytest.param("calories_per_serving", 100000000, id="calories-too-many-digits"),
    pytest.param("protein_g", 100000000, id="protein-too-many-digits"),
    pytest.param("carbs_g", 100000000, id="carbs-too-many-digits"),
    pytest.param("fat_g", 100000000, id="fat-too-many-digits"),
    pytest.param("calories_per_serving", 1.234, id="calories-too-many-decimals"),
    pytest.param("protein_g", 1.234, id="protein-too-many-decimals"),
    pytest.param("carbs_g", 1.234, id="carbs-too-many-decimals"),
    pytest.param("fat_g", 1.234, id="fat-too-many-decimals"),
)

INVALID_PATH_CASES = (
    pytest.param("GET", "/users/not-an-integer", None, "user_id", id="user-id"),
    pytest.param("GET", "/foods/not-an-integer", None, "food_id", id="food-id"),
    pytest.param(
        "GET",
        "/clients/not-an-integer/goals",
        None,
        "client_id",
        id="client-id",
    ),
    pytest.param(
        "GET",
        "/meal-plans/not-an-integer",
        None,
        "meal_plan_id",
        id="meal-plan-id",
    ),
    pytest.param(
        "POST",
        "/meal-plans/not-an-integer/meals",
        {"meal_date": date.today().isoformat(), "meal_type": "breakfast"},
        "meal_plan_id",
        id="meal-plan-id-on-create-meal",
    ),
    pytest.param(
        "GET",
        "/meals/not-an-integer",
        None,
        "meal_id",
        id="meal-id",
    ),
    pytest.param(
        "DELETE",
        "/meals/1/items/not-an-integer",
        None,
        "item_id",
        id="meal-item-id",
    ),
    pytest.param(
        "GET",
        "/providers/not-an-integer/clients",
        None,
        "provider_id",
        id="provider-id",
    ),
)


@pytest.fixture
def validation_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    """Run the in-memory API with a valid admin actor for request validation."""
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("ADMIN_TEST_TOKEN", ADMIN_TOKEN)
    monkeypatch.setenv("ADMIN_TEST_USER_ID", "3")

    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            now = datetime.now(UTC)
            store = client.app.state.user_service.store
            with store.lock:
                store.users[3] = User(
                    id=3,
                    email="validation-admin@example.com",
                    full_name="Validation Admin",
                    role=Role.ADMIN,
                    created_at=now,
                    updated_at=now,
                )
            yield client
    finally:
        get_settings.cache_clear()


def _assert_validation_error(
    response: Any,
    expected_location: tuple[str, ...],
) -> None:
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert isinstance(errors, list) and errors
    assert all({"loc", "msg", "type"} <= error.keys() for error in errors)
    assert any(
        tuple(error["loc"][: len(expected_location)]) == expected_location
        for error in errors
    )


@pytest.mark.parametrize(
    ("method", "path", "payload", "expected_location"),
    INVALID_REQUEST_CASES,
)
def test_invalid_request_bodies_return_documented_422(
    validation_client: TestClient,
    method: str,
    path: str,
    payload: dict[str, object],
    expected_location: tuple[str, ...],
) -> None:
    """Reject invalid fields, values, formats, and extra request properties."""
    response = validation_client.request(
        method,
        path,
        headers=ADMIN_HEADERS,
        json=payload,
    )
    _assert_validation_error(response, expected_location)


@pytest.mark.parametrize(("field", "invalid_value"), FOOD_NUMERIC_INVALID_CASES)
def test_food_nutrition_fields_enforce_decimal_constraints(
    validation_client: TestClient,
    field: str,
    invalid_value: float,
) -> None:
    """Reject negative, over-precision, and over-sized nutrition values."""
    payload: dict[str, object] = {
        "name": "Food",
        "serving_size": "1 serving",
        "calories_per_serving": 150,
        "protein_g": 5,
        "carbs_g": 27,
        "fat_g": 3,
    }
    payload[field] = invalid_value
    response = validation_client.post(
        "/foods",
        headers=ADMIN_HEADERS,
        json=payload,
    )
    _assert_validation_error(response, ("body", field))


@pytest.mark.parametrize(
    ("method", "path", "payload", "parameter_name"),
    INVALID_PATH_CASES,
)
def test_invalid_path_parameters_return_documented_422(
    validation_client: TestClient,
    method: str,
    path: str,
    payload: dict[str, object] | None,
    parameter_name: str,
) -> None:
    """Reject non-integer IDs and identify the invalid path parameter."""
    request_options: dict[str, Any] = {"headers": ADMIN_HEADERS}
    if payload is not None:
        request_options["json"] = payload
    response = validation_client.request(method, path, **request_options)

    _assert_validation_error(response, ("path", parameter_name))
    assert any(
        error["type"] == "int_parsing" and error["loc"] == ["path", parameter_name]
        for error in response.json()["detail"]
    )
