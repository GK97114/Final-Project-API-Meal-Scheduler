from datetime import date
from decimal import Decimal

import pytest

from app.exceptions import (
    ActiveMealPlanConflictError,
    DuplicateUserError,
    FoodInUseError,
    MealPlanDateConflictError,
    MealPlanNotEmptyError,
)
from app.in_memory_store import InMemoryStore
from app.models.enums import MealStatus, MealType
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.schemas.food import FoodCreate
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate
from app.schemas.users import UserCreate
from app.services.food.in_memory import InMemoryFoodService
from app.services.meal_plans.in_memory import InMemoryMealPlanService
from app.services.users.in_memory import InMemoryUserService


@pytest.fixture
def store() -> InMemoryStore:
    return InMemoryStore()


def create_client(store: InMemoryStore):
    return InMemoryUserService(store).create_user(
        UserCreate(
            email="client@example.com",
            full_name="A Client",
            password="example-password",
        )
    )


def test_user_service_hashes_password_and_rejects_case_insensitive_duplicate(
    store: InMemoryStore,
) -> None:
    service = InMemoryUserService(store)
    user = service.create_user(
        UserCreate(
            email="client@example.com",
            full_name="A Client",
            password="example-password",
        )
    )

    assert user.password_hash != "example-password"

    with pytest.raises(DuplicateUserError):
        service.create_user(
            UserCreate(
                email="CLIENT@example.com",
                full_name="Another Client",
                password="another-password",
            )
        )


def test_food_cannot_be_deleted_while_a_planned_meal_item_uses_it(
    store: InMemoryStore,
) -> None:
    food_service = InMemoryFoodService(store)
    food = food_service.create_food(
        FoodCreate(
            name="Oats",
            serving_size="40 g",
            calories_per_serving=150,
            protein_g=5,
            carbs_g=27,
            fat_g=3,
        )
    )
    store.planned_meal_items[1] = PlannedMealItem(
        id=1,
        planned_meal_id=1,
        food_id=food.id,
        servings=Decimal(1),
    )

    with pytest.raises(FoodInUseError):
        food_service.delete_food(food.id)


def test_meal_plan_service_rejects_second_active_plan_and_deleting_nonempty_plan(
    store: InMemoryStore,
) -> None:
    client = create_client(store)
    service = InMemoryMealPlanService(store)
    first_plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=True,
        )
    )
    second_plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 28),
        )
    )

    with pytest.raises(ActiveMealPlanConflictError):
        service.update_meal_plan(
            second_plan.id,
            MealPlanUpdate(
                start_date=date(2026, 2, 1),
                end_date=date(2026, 2, 28),
                is_active=True,
            ),
        )

    store.planned_meals[1] = PlannedMeal(
        id=1,
        meal_plan_id=first_plan.id,
        meal_date=date(2026, 1, 10),
        meal_type=MealType.LUNCH,
        status=MealStatus.PLANNED,
    )
    with pytest.raises(MealPlanNotEmptyError):
        service.delete_meal_plan(first_plan.id)


def test_meal_plan_dates_cannot_exclude_existing_meals(store: InMemoryStore) -> None:
    client = create_client(store)
    service = InMemoryMealPlanService(store)
    plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
        )
    )
    store.planned_meals[1] = PlannedMeal(
        id=1,
        meal_plan_id=plan.id,
        meal_date=date(2026, 1, 10),
        meal_type=MealType.LUNCH,
        status=MealStatus.PLANNED,
    )

    with pytest.raises(MealPlanDateConflictError):
        service.update_meal_plan(
            plan.id,
            MealPlanUpdate(
                start_date=date(2026, 1, 11),
                end_date=date(2026, 1, 31),
                is_active=False,
            ),
        )
