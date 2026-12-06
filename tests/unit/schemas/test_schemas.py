from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.enums import MealType, Role
from app.models.user import User
from app.schemas.food import FoodCreate
from app.schemas.meal_plans import MealPlanCreate
from app.schemas.nutrition_goals import NutritionGoalUpdate
from app.schemas.planned_meal_items import PlannedMealItemCreate
from app.schemas.planned_meals import PlannedMealCreate
from app.schemas.provider_clients import ProviderClientCreate
from app.schemas.users import UserCreate, UserResponse


def valid_food_payload() -> dict[str, object]:
    return {
        "name": "Rolled oats",
        "serving_size": "40 g",
        "calories_per_serving": Decimal("150.00"),
        "protein_g": Decimal("5.00"),
        "carbs_g": Decimal("27.00"),
        "fat_g": Decimal("3.00"),
    }


def test_user_schema_strips_whitespace_and_rejects_invalid_email_or_extra_fields() -> (
    None
):
    user = UserCreate(email="client@example.com", full_name="  Jordan Lee  ")

    assert user.full_name == "Jordan Lee"

    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", full_name="Jordan Lee")
    with pytest.raises(ValidationError):
        UserCreate(
            email="client@example.com",
            full_name="Jordan Lee",
            role=Role.CLIENT,
        )


def test_user_response_validates_from_orm_attributes() -> None:
    now = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
    user = User(
        id=1,
        email="client@example.com",
        full_name="Jordan Lee",
        role=Role.CLIENT,
        created_at=now,
        updated_at=now,
    )

    response = UserResponse.model_validate(user)

    assert response.model_dump() == {
        "id": 1,
        "email": "client@example.com",
        "full_name": "Jordan Lee",
        "role": Role.CLIENT,
        "created_at": now,
        "updated_at": now,
    }


@pytest.mark.parametrize(
    "field",
    ["calories_per_serving", "protein_g", "carbs_g", "fat_g"],
)
def test_food_schema_rejects_negative_macros(field: str) -> None:
    payload = valid_food_payload()
    payload[field] = Decimal("-0.01")

    with pytest.raises(ValidationError):
        FoodCreate(**payload)


def test_food_schema_allows_zero_macros_but_enforces_decimal_precision() -> None:
    payload = valid_food_payload()
    payload.update(
        calories_per_serving=Decimal(0),
        protein_g=Decimal(0),
        carbs_g=Decimal(0),
        fat_g=Decimal(0),
        brand=None,
    )
    food = FoodCreate(**payload)

    assert food.calories_per_serving == 0
    assert food.brand is None

    payload["calories_per_serving"] = Decimal("1.001")
    with pytest.raises(ValidationError):
        FoodCreate(**payload)


def test_meal_plan_schema_validates_date_range_client_id_and_default_active_state() -> (
    None
):
    payload = {
        "client_id": 2,
        "start_date": date(2026, 1, 1),
        "end_date": date(2026, 1, 31),
    }

    plan = MealPlanCreate(**payload)

    assert plan.is_active is False
    with pytest.raises(ValidationError):
        MealPlanCreate(**{**payload, "end_date": date(2025, 12, 31)})
    with pytest.raises(ValidationError):
        MealPlanCreate(**{**payload, "client_id": 0})


@pytest.mark.parametrize(
    "field",
    ["daily_calorie_target", "daily_protein_target_g"],
)
def test_nutrition_goal_schema_requires_positive_targets(field: str) -> None:
    payload = {
        "daily_calorie_target": Decimal("2000.00"),
        "daily_protein_target_g": Decimal("120.00"),
    }
    payload[field] = Decimal(0)

    with pytest.raises(ValidationError):
        NutritionGoalUpdate(**payload)


def test_planned_meal_schema_accepts_domain_enum_and_rejects_unknown_value() -> None:
    meal = PlannedMealCreate(
        meal_date=date(2026, 1, 20),
        meal_type=MealType.LUNCH,
    )

    assert meal.meal_type is MealType.LUNCH
    with pytest.raises(ValidationError):
        PlannedMealCreate(meal_date=date(2026, 1, 20), meal_type="brunch")


@pytest.mark.parametrize(
    ("field", "value"),
    [("food_id", 0), ("servings", Decimal(0)), ("servings", Decimal(-1))],
)
def test_planned_meal_item_schema_requires_positive_food_and_servings(
    field: str,
    value: int | Decimal,
) -> None:
    payload: dict[str, object] = {
        "food_id": 12,
        "servings": Decimal("1.250"),
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        PlannedMealItemCreate(**payload)


def test_planned_meal_item_schema_enforces_serving_precision() -> None:
    with pytest.raises(ValidationError):
        PlannedMealItemCreate(food_id=12, servings=Decimal("1.0001"))


def test_provider_client_schema_requires_positive_client_id() -> None:
    assert ProviderClientCreate(client_id=2).client_id == 2

    with pytest.raises(ValidationError):
        ProviderClientCreate(client_id=0)
