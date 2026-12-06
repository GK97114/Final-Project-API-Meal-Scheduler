"""Tests for the in-memory goal and meal services."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.exceptions import (
    ClientNotAssignedError,
    ForbiddenError,
    FutureMealError,
    InvalidTransitionError,
    MealFinalizedError,
    MealOutsidePlanError,
    MealSlotConflictError,
    NotFoundError,
)
from app.in_memory_store import InMemoryStore
from app.models.enums import MealStatus, MealType, Role
from app.models.meal_plans import MealPlan
from app.models.provider_clients import ProviderClient
from app.models.user import User
from app.schemas.food import FoodCreate
from app.schemas.nutrition_goals import NutritionGoalUpdate
from app.schemas.planned_meal_items import PlannedMealItemCreate, PlannedMealItemUpdate
from app.schemas.planned_meals import PlannedMealCreate
from app.services.food.in_memory import InMemoryFoodService
from app.services.goals.in_memory import InMemoryGoalService
from app.services.meals.in_memory import InMemoryPlannedMealService


@pytest.fixture
def store() -> InMemoryStore:
    return InMemoryStore()


def add_user(store: InMemoryStore, user_id: int, role: Role) -> User:
    now = datetime.now(UTC)
    user = User(
        id=user_id,
        email=f"{role.value}{user_id}@example.com",
        full_name=f"Test {role.value}",
        role=role,
        created_at=now,
        updated_at=now,
    )
    store.users[user_id] = user
    return user


def add_plan(store: InMemoryStore, client_id: int, plan_id: int = 1) -> MealPlan:
    now = datetime.now(UTC)
    today = now.date()
    plan = MealPlan(
        id=plan_id,
        client_id=client_id,
        start_date=today - timedelta(days=1),
        end_date=today + timedelta(days=30),
        is_active=False,
        created_at=now,
        updated_at=now,
    )
    store.meal_plans[plan_id] = plan
    return plan


def add_assignment(store: InMemoryStore, provider_id: int, client_id: int) -> None:
    now = datetime.now(UTC)
    store.provider_clients[1] = ProviderClient(
        id=1,
        provider_id=provider_id,
        client_id=client_id,
        created_at=now,
        updated_at=now,
    )


def test_goal_service_upserts_one_goal_and_enforces_read_and_write_access(
    store: InMemoryStore,
) -> None:
    client = add_user(store, 1, Role.CLIENT)
    provider = add_user(store, 2, Role.PROVIDER)
    other_provider = add_user(store, 3, Role.PROVIDER)
    add_assignment(store, provider.id, client.id)
    service = InMemoryGoalService(store)
    goal_data = NutritionGoalUpdate(
        daily_calorie_target=2000,
        daily_protein_target_g=120,
    )

    created = service.set_goal(client.id, goal_data, provider)
    assert service.get_goal(client.id, client) is created
    assert created.daily_calorie_target == Decimal(2000)

    updated = service.set_goal(
        client.id,
        NutritionGoalUpdate(
            daily_calorie_target=2200,
            daily_protein_target_g=130,
        ),
        provider,
    )
    assert updated.id == created.id
    assert updated.daily_calorie_target == Decimal(2200)
    assert len(store.nutrition_goals) == 1

    with pytest.raises(ClientNotAssignedError):
        service.get_goal(client.id, other_provider)
    with pytest.raises(ForbiddenError):
        service.set_goal(client.id, goal_data, client)
    with pytest.raises(NotFoundError):
        service.get_goal(999, provider)


def test_goal_service_requires_existing_client_and_existing_goal_for_get(
    store: InMemoryStore,
) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    service = InMemoryGoalService(store)

    with pytest.raises(NotFoundError):
        service.get_goal(100, admin)
    with pytest.raises(NotFoundError):
        service.set_goal(
            100,
            NutritionGoalUpdate(
                daily_calorie_target=2000,
                daily_protein_target_g=120,
            ),
            admin,
        )


def test_meal_service_checks_plan_dates_and_duplicate_slots(
    store: InMemoryStore,
) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    plan = add_plan(store, client.id)
    service = InMemoryPlannedMealService(store)
    create = PlannedMealCreate(
        meal_date=plan.start_date,
        meal_type=MealType.BREAKFAST,
    )

    service.create_meal(plan.id, create, admin)
    with pytest.raises(MealSlotConflictError):
        service.create_meal(plan.id, create, admin)
    with pytest.raises(MealOutsidePlanError):
        service.create_meal(
            plan.id,
            PlannedMealCreate(
                meal_date=plan.end_date + timedelta(days=1),
                meal_type=MealType.LUNCH,
            ),
            admin,
        )


def test_meal_reads_are_limited_to_the_client_and_assigned_provider(
    store: InMemoryStore,
) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    other_client = add_user(store, 3, Role.CLIENT)
    provider = add_user(store, 4, Role.PROVIDER)
    add_assignment(store, provider.id, client.id)
    client_plan = add_plan(store, client.id, plan_id=1)
    other_plan = add_plan(store, other_client.id, plan_id=2)
    service = InMemoryPlannedMealService(store)
    client_meal = service.create_meal(
        client_plan.id,
        PlannedMealCreate(
            meal_date=client_plan.start_date,
            meal_type=MealType.BREAKFAST,
        ),
        admin,
    )
    other_meal = service.create_meal(
        other_plan.id,
        PlannedMealCreate(
            meal_date=other_plan.start_date,
            meal_type=MealType.BREAKFAST,
        ),
        admin,
    )

    assert service.list_meals(client) == [client_meal]
    assert service.list_meals(provider) == [client_meal]
    assert service.list_meals(admin) == [client_meal, other_meal]
    assert service.get_meal(client_meal.id, provider) is client_meal
    with pytest.raises(NotFoundError):
        service.get_meal(other_meal.id, client)
    with pytest.raises(ClientNotAssignedError):
        service.list_meals(provider, meal_plan_id=other_plan.id)


def test_meal_status_transitions_and_future_eating_rules(store: InMemoryStore) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    plan = add_plan(store, client.id)
    service = InMemoryPlannedMealService(store)
    future_meal = service.create_meal(
        plan.id,
        PlannedMealCreate(
            meal_date=datetime.now(UTC).date() + timedelta(days=1),
            meal_type=MealType.LUNCH,
        ),
        admin,
    )

    with pytest.raises(FutureMealError):
        service.mark_eaten(future_meal.id, client)

    skipped = service.mark_skipped(future_meal.id, client)
    assert skipped.status is MealStatus.SKIPPED
    with pytest.raises(InvalidTransitionError):
        service.mark_eaten(future_meal.id, client)
    with pytest.raises(ForbiddenError):
        service.mark_skipped(future_meal.id, add_user(store, 3, Role.PROVIDER))


def test_meal_items_require_food_and_remain_locked_after_terminal_status(
    store: InMemoryStore,
) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    plan = add_plan(store, client.id)
    meal_service = InMemoryPlannedMealService(store)
    food_service = InMemoryFoodService(store)
    meal = meal_service.create_meal(
        plan.id,
        PlannedMealCreate(meal_date=plan.start_date, meal_type=MealType.DINNER),
        admin,
    )
    item_data = PlannedMealItemCreate(food_id=999, servings=Decimal("1.5"))
    with pytest.raises(NotFoundError):
        meal_service.add_item(meal.id, item_data, admin)

    food = food_service.create_food(
        FoodCreate(
            name="Rice",
            serving_size="1 cup",
            calories_per_serving=200,
            protein_g=4,
            carbs_g=45,
            fat_g=1,
        )
    )
    item = meal_service.add_item(
        meal.id,
        PlannedMealItemCreate(food_id=food.id, servings=Decimal("1.5")),
        admin,
    )
    updated = meal_service.update_item(
        meal.id,
        item.id,
        PlannedMealItemUpdate(food_id=food.id, servings=Decimal(2)),
        admin,
    )
    assert updated.servings == Decimal("2.000")

    meal_service.mark_skipped(meal.id, client)
    with pytest.raises(MealFinalizedError):
        meal_service.delete_item(meal.id, item.id, admin)


def test_deleting_planned_meal_removes_its_items(store: InMemoryStore) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    plan = add_plan(store, client.id)
    service = InMemoryPlannedMealService(store)
    food = InMemoryFoodService(store).create_food(
        FoodCreate(
            name="Apple",
            serving_size="1 medium",
            calories_per_serving=95,
            protein_g=0,
            carbs_g=25,
            fat_g=0,
        )
    )
    meal = service.create_meal(
        plan.id,
        PlannedMealCreate(meal_date=plan.start_date, meal_type=MealType.SNACK),
        admin,
    )
    item = service.add_item(
        meal.id,
        PlannedMealItemCreate(food_id=food.id, servings=Decimal(1)),
        admin,
    )

    service.delete_meal(meal.id, admin)

    assert meal.id not in store.planned_meals
    assert item.id not in store.planned_meal_items


def test_meal_item_deletion_checks_meal_ownership(store: InMemoryStore) -> None:
    admin = add_user(store, 1, Role.ADMIN)
    client = add_user(store, 2, Role.CLIENT)
    plan = add_plan(store, client.id)
    food_service = InMemoryFoodService(store)
    meal_service = InMemoryPlannedMealService(store)
    food = food_service.create_food(
        FoodCreate(
            name="Apple",
            serving_size="1 medium",
            calories_per_serving=95,
            protein_g=0,
            carbs_g=25,
            fat_g=0,
        )
    )
    first_meal = meal_service.create_meal(
        plan.id,
        PlannedMealCreate(meal_date=plan.start_date, meal_type=MealType.LUNCH),
        admin,
    )
    second_meal = meal_service.create_meal(
        plan.id,
        PlannedMealCreate(meal_date=plan.start_date, meal_type=MealType.DINNER),
        admin,
    )
    first_item = meal_service.add_item(
        first_meal.id,
        PlannedMealItemCreate(food_id=food.id, servings=Decimal(1)),
        admin,
    )
    second_item = meal_service.add_item(
        second_meal.id,
        PlannedMealItemCreate(food_id=food.id, servings=Decimal(1)),
        admin,
    )

    meal_service.delete_item(first_meal.id, first_item.id, admin)

    assert first_item.id not in store.planned_meal_items
    with pytest.raises(NotFoundError):
        meal_service.delete_item(first_meal.id, second_item.id, admin)
