"""Validate the served OpenAPI document and expected API contract."""

from typing import Any

import pytest
from openapi_spec_validator import validate
from starlette.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.conformance

OperationKey = tuple[str, str]

EXPECTED_RESPONSE_CODES: dict[OperationKey, frozenset[str]] = {
    ("get", "/users"): frozenset({"200", "401", "403"}),
    ("post", "/users"): frozenset({"201", "401", "403", "409", "422"}),
    ("get", "/users/{user_id}"): frozenset({"200", "401", "404", "422"}),
    ("put", "/users/{user_id}"): frozenset({"200", "401", "403", "404", "409", "422"}),
    ("delete", "/users/{user_id}"): frozenset(
        {"204", "401", "403", "404", "409", "422"}
    ),
    ("get", "/foods"): frozenset({"200", "401"}),
    ("get", "/foods/{food_id}"): frozenset({"200", "401", "404", "422"}),
    ("post", "/foods"): frozenset({"201", "401", "403", "422"}),
    ("put", "/foods/{food_id}"): frozenset({"200", "401", "403", "404", "422"}),
    ("delete", "/foods/{food_id}"): frozenset(
        {"204", "401", "403", "404", "409", "422"}
    ),
    ("get", "/clients/{client_id}/goals"): frozenset(
        {"200", "401", "403", "404", "422"}
    ),
    ("put", "/clients/{client_id}/goals"): frozenset(
        {"200", "401", "403", "404", "409", "422"}
    ),
    ("get", "/meal-plans"): frozenset({"200", "401", "403"}),
    ("get", "/meal-plans/{meal_plan_id}"): frozenset(
        {"200", "401", "403", "404", "422"}
    ),
    ("post", "/meal-plans"): frozenset({"201", "401", "403", "404", "409", "422"}),
    ("put", "/meal-plans/{meal_plan_id}"): frozenset(
        {"200", "401", "403", "404", "409", "422"}
    ),
    ("delete", "/meal-plans/{meal_plan_id}"): frozenset(
        {"204", "401", "403", "404", "409", "422"}
    ),
    ("get", "/meals"): frozenset({"200", "401", "403", "404", "422"}),
    ("get", "/meals/{meal_id}"): frozenset({"200", "401", "403", "404", "422"}),
    ("delete", "/meals/{meal_id}"): frozenset(
        {"204", "401", "403", "404", "409", "422"}
    ),
    ("post", "/meal-plans/{meal_plan_id}/meals"): frozenset(
        {"201", "401", "403", "404", "409", "422"}
    ),
    ("patch", "/meals/{meal_id}/eaten"): frozenset(
        {"200", "401", "403", "404", "409", "422"}
    ),
    ("patch", "/meals/{meal_id}/skipped"): frozenset(
        {"200", "401", "403", "404", "409", "422"}
    ),
    ("post", "/meals/{meal_id}/items"): frozenset(
        {"201", "401", "403", "404", "409", "422"}
    ),
    ("put", "/meals/{meal_id}/items/{item_id}"): frozenset(
        {"200", "401", "403", "404", "409", "422"}
    ),
    ("delete", "/meals/{meal_id}/items/{item_id}"): frozenset(
        {"204", "401", "403", "404", "409", "422"}
    ),
    ("get", "/providers/{provider_id}/clients"): frozenset(
        {"200", "401", "403", "404", "422"}
    ),
    ("post", "/providers/{provider_id}/clients"): frozenset(
        {"201", "401", "403", "404", "409", "422"}
    ),
    ("get", "/health"): frozenset({"200"}),
}

EXPECTED_REQUEST_SCHEMAS: dict[OperationKey, str] = {
    ("post", "/users"): "UserCreate",
    ("put", "/users/{user_id}"): "UserUpdate",
    ("post", "/foods"): "FoodCreate",
    ("put", "/foods/{food_id}"): "FoodUpdate",
    ("put", "/clients/{client_id}/goals"): "NutritionGoalUpdate",
    ("post", "/meal-plans"): "MealPlanCreate",
    ("put", "/meal-plans/{meal_plan_id}"): "MealPlanUpdate",
    ("post", "/meal-plans/{meal_plan_id}/meals"): "PlannedMealCreate",
    ("post", "/meals/{meal_id}/items"): "PlannedMealItemCreate",
    ("put", "/meals/{meal_id}/items/{item_id}"): "PlannedMealItemUpdate",
    ("post", "/providers/{provider_id}/clients"): "ProviderClientCreate",
}

EXPECTED_SUCCESS_SCHEMAS: dict[OperationKey, tuple[str, str, str]] = {
    ("get", "/users"): ("200", "array", "UserResponse"),
    ("post", "/users"): ("201", "object", "UserResponse"),
    ("get", "/users/{user_id}"): ("200", "object", "UserResponse"),
    ("put", "/users/{user_id}"): ("200", "object", "UserResponse"),
    ("get", "/foods"): ("200", "array", "FoodResponse"),
    ("get", "/foods/{food_id}"): ("200", "object", "FoodResponse"),
    ("post", "/foods"): ("201", "object", "FoodResponse"),
    ("put", "/foods/{food_id}"): ("200", "object", "FoodResponse"),
    ("get", "/clients/{client_id}/goals"): (
        "200",
        "object",
        "NutritionGoalResponse",
    ),
    ("put", "/clients/{client_id}/goals"): (
        "200",
        "object",
        "NutritionGoalResponse",
    ),
    ("get", "/meal-plans"): ("200", "array", "MealPlanResponse"),
    ("get", "/meal-plans/{meal_plan_id}"): ("200", "object", "MealPlanResponse"),
    ("post", "/meal-plans"): ("201", "object", "MealPlanResponse"),
    ("put", "/meal-plans/{meal_plan_id}"): ("200", "object", "MealPlanResponse"),
    ("get", "/meals"): ("200", "array", "PlannedMealResponse"),
    ("get", "/meals/{meal_id}"): ("200", "object", "PlannedMealResponse"),
    ("post", "/meal-plans/{meal_plan_id}/meals"): (
        "201",
        "object",
        "PlannedMealResponse",
    ),
    ("patch", "/meals/{meal_id}/eaten"): ("200", "object", "PlannedMealResponse"),
    ("patch", "/meals/{meal_id}/skipped"): ("200", "object", "PlannedMealResponse"),
    ("post", "/meals/{meal_id}/items"): (
        "201",
        "object",
        "PlannedMealItemResponse",
    ),
    ("put", "/meals/{meal_id}/items/{item_id}"): (
        "200",
        "object",
        "PlannedMealItemResponse",
    ),
    ("get", "/providers/{provider_id}/clients"): (
        "200",
        "array",
        "ProviderClientResponse",
    ),
    ("post", "/providers/{provider_id}/clients"): (
        "201",
        "object",
        "ProviderClientResponse",
    ),
    ("get", "/health"): ("200", "object", "HealthResponse"),
}

EXPECTED_COMPONENT_FIELDS = {
    "ErrorResponse": {"detail"},
    "FoodCreate": {
        "brand",
        "calories_per_serving",
        "carbs_g",
        "fat_g",
        "name",
        "protein_g",
        "serving_size",
    },
    "FoodResponse": {
        "brand",
        "calories_per_serving",
        "carbs_g",
        "created_at",
        "fat_g",
        "id",
        "name",
        "owner_id",
        "protein_g",
        "serving_size",
        "updated_at",
    },
    "FoodUpdate": {
        "brand",
        "calories_per_serving",
        "carbs_g",
        "fat_g",
        "name",
        "protein_g",
        "serving_size",
    },
    "HealthResponse": {"status"},
    "HTTPValidationError": {"detail"},
    "MealPlanCreate": {"client_id", "end_date", "is_active", "start_date"},
    "MealPlanResponse": {
        "client_id",
        "created_at",
        "end_date",
        "id",
        "is_active",
        "start_date",
        "updated_at",
    },
    "MealPlanUpdate": {"end_date", "is_active", "start_date"},
    "NutritionGoalResponse": {
        "client_id",
        "created_at",
        "daily_calorie_target",
        "daily_protein_target_g",
        "updated_at",
    },
    "NutritionGoalUpdate": {"daily_calorie_target", "daily_protein_target_g"},
    "PlannedMealCreate": {"meal_date", "meal_type"},
    "PlannedMealItemCreate": {"food_id", "servings"},
    "PlannedMealItemResponse": {
        "created_at",
        "food_id",
        "id",
        "planned_meal_id",
        "servings",
        "updated_at",
    },
    "PlannedMealItemUpdate": {"food_id", "servings"},
    "PlannedMealResponse": {
        "created_at",
        "id",
        "meal_date",
        "meal_plan_id",
        "meal_type",
        "status",
        "updated_at",
    },
    "ProviderClientCreate": {"client_id"},
    "ProviderClientResponse": {"client_id", "created_at", "provider_id"},
    "UserCreate": {"email", "full_name"},
    "UserResponse": {"created_at", "email", "full_name", "id", "role", "updated_at"},
    "UserUpdate": {"email", "full_name"},
    "ValidationError": {"ctx", "input", "loc", "msg", "type"},
}

OPTIONAL_COMPONENT_FIELDS = {
    "FoodCreate": {"brand"},
    "FoodResponse": {"brand", "owner_id"},
    "FoodUpdate": {"brand"},
    "HTTPValidationError": {"detail"},
    "MealPlanCreate": {"is_active"},
    "ValidationError": {"ctx", "input"},
}

EXPECTED_ENUM_VALUES = {
    "MealStatus": {"planned", "eaten", "skipped"},
    "MealType": {"breakfast", "lunch", "dinner", "snack"},
    "Role": {"admin", "provider", "client"},
}


@pytest.fixture
def served_openapi_document(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, Any]:
    """Fetch the OpenAPI document from the running in-memory application."""
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    return response.json()


def test_served_openapi_document_is_valid(
    served_openapi_document: dict[str, Any],
) -> None:
    """Validate the actual /openapi.json response against the OpenAPI specification."""
    validate(served_openapi_document)


def test_openapi_lists_expected_routes_and_methods(
    served_openapi_document: dict[str, Any],
) -> None:
    """Ensure every expected route and HTTP method is part of the published contract."""
    expected_operations: dict[str, set[str]] = {}
    for method, path in EXPECTED_RESPONSE_CODES:
        expected_operations.setdefault(path, set()).add(method)

    actual_operations = {
        path: {
            method
            for method in ("get", "post", "put", "patch", "delete")
            if method in path_item
        }
        for path, path_item in served_openapi_document["paths"].items()
    }

    assert actual_operations == expected_operations


def test_openapi_request_and_response_models_have_expected_fields(
    served_openapi_document: dict[str, Any],
) -> None:
    """Check model properties, required fields, and enum values."""
    components = served_openapi_document["components"]["schemas"]

    for name, expected_fields in EXPECTED_COMPONENT_FIELDS.items():
        component = components[name]
        assert set(component["properties"]) == expected_fields, name
        assert set(component.get("required", [])) == (
            expected_fields - OPTIONAL_COMPONENT_FIELDS.get(name, set())
        ), name

    for name, expected_values in EXPECTED_ENUM_VALUES.items():
        assert set(components[name]["enum"]) == expected_values, name


def test_openapi_documents_request_response_schemas_and_status_codes(
    served_openapi_document: dict[str, Any],
) -> None:
    """Check request models, success schemas, and documented success/error codes."""
    paths = served_openapi_document["paths"]

    for (method, path), expected_codes in EXPECTED_RESPONSE_CODES.items():
        operation = paths[path][method]
        assert set(operation["responses"]) == expected_codes, (method, path)

        for status_code, component_name in (
            ("404", "ErrorResponse"),
            ("409", "ErrorResponse"),
            ("422", "HTTPValidationError"),
        ):
            if status_code in expected_codes:
                error_schema = operation["responses"][status_code]["content"][
                    "application/json"
                ]["schema"]
                assert error_schema["$ref"] == (
                    f"#/components/schemas/{component_name}"
                ), (method, path, status_code)

        if "204" in expected_codes:
            assert "content" not in operation["responses"]["204"], (method, path)

    for (method, path), component_name in EXPECTED_REQUEST_SCHEMAS.items():
        request_body = paths[path][method]["requestBody"]
        assert request_body["required"] is True, (method, path)
        request_schema = request_body["content"]["application/json"]["schema"]
        assert request_schema["$ref"] == f"#/components/schemas/{component_name}"

    for (method, path), (
        status_code,
        kind,
        component_name,
    ) in EXPECTED_SUCCESS_SCHEMAS.items():
        response_schema = paths[path][method]["responses"][status_code]["content"][
            "application/json"
        ]["schema"]
        if kind == "array":
            assert response_schema["type"] == "array", (method, path)
            response_schema = response_schema["items"]
        assert response_schema["$ref"] == f"#/components/schemas/{component_name}", (
            method,
            path,
        )
