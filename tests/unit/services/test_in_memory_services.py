"""In-memory tests for the user, food, and meal plan services, ensuring proper handling of creation, updates, and deletion constraints, including reference checks."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.exceptions import (
    ActiveMealPlanConflictError,
    DuplicateUserError,
    FoodInUseError,
    ForbiddenError,
    MealPlanDateConflictError,
    MealPlanNotEmptyError,
    NotFoundError,
    UserInUseError,
)
from app.in_memory_store import InMemoryStore
from app.models.enums import MealStatus, MealType, Role
from app.models.meal_plans import MealPlan
from app.models.nutrition_goals import NutritionGoal
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.provider_clients import ProviderClient
from app.models.user import User
from app.schemas.food import FoodCreate, FoodUpdate
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate
from app.schemas.users import UserCreate, UserUpdate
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
        )
    )


def create_admin(store: InMemoryStore) -> User:
    admin = User(
        id=max(store.users.keys(), default=0) + 1,
        email="admin@example.com",
        full_name="An Admin",
        role=Role.ADMIN,
    )
    store.users[admin.id] = admin
    return admin


def test_user_service_creates_client_and_rejects_case_insensitive_duplicate(
    store: InMemoryStore,
) -> None:
    service = InMemoryUserService(store)
    user = service.create_user(
        UserCreate(
            email="client@example.com",
            full_name="A Client",
        )
    )

    assert user.role.value == "client"

    with pytest.raises(DuplicateUserError):
        service.create_user(
            UserCreate(
                email="CLIENT@example.com",
                full_name="Another Client",
            )
        )


def test_user_service_updates_fields_and_rejects_duplicate_email(
    store: InMemoryStore,
) -> None:
    service = InMemoryUserService(store)
    user = service.create_user(
        UserCreate(email="client@example.com", full_name="A Client")
    )
    other_user = service.create_user(
        UserCreate(email="other@example.com", full_name="Other Client")
    )

    updated = service.update_user(
        user.id,
        UserUpdate(email="renamed@example.com", full_name="Updated Client"),
    )

    assert updated.email == "renamed@example.com"
    assert updated.full_name == "Updated Client"
    assert service.get_user(user.id) is updated
    assert service.list_users() == [updated, other_user]

    with pytest.raises(DuplicateUserError):
        service.update_user(
            user.id,
            UserUpdate(email="OTHER@example.com", full_name="Updated Client"),
        )


@pytest.mark.parametrize("reference", ["food", "assignment", "goal", "plan"])
def test_user_cannot_be_deleted_while_referenced(
    store: InMemoryStore,
    reference: str,
) -> None:
    user = create_client(store)
    now = datetime.now(UTC)

    if reference == "food":
        food = InMemoryFoodService(store).create_food(
            FoodCreate(
                name="Oats",
                serving_size="40 g",
                calories_per_serving=150,
                protein_g=5,
                carbs_g=27,
                fat_g=3,
            )
        )
        food.owner_id = user.id
    elif reference == "assignment":
        store.provider_clients[1] = ProviderClient(
            id=1,
            provider_id=2,
            client_id=user.id,
            created_at=now,
            updated_at=now,
        )
    elif reference == "goal":
        store.nutrition_goals[1] = NutritionGoal(
            id=1,
            client_id=user.id,
            daily_calorie_target=2000,
            daily_protein_target_g=120,
            created_at=now,
            updated_at=now,
        )
    else:
        store.meal_plans[1] = MealPlan(
            id=1,
            client_id=user.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=False,
            created_at=now,
            updated_at=now,
        )

    with pytest.raises(UserInUseError):
        InMemoryUserService(store).delete_user(user.id)


def test_user_service_deletes_unreferenced_user_and_reports_missing_ids(
    store: InMemoryStore,
) -> None:
    service = InMemoryUserService(store)
    user = create_client(store)

    service.delete_user(user.id)

    assert store.users == {}
    with pytest.raises(NotFoundError):
        service.get_user(user.id)
    with pytest.raises(NotFoundError):
        service.update_user(
            user.id,
            UserUpdate(email="missing@example.com", full_name="Missing"),
        )
    with pytest.raises(NotFoundError):
        service.delete_user(user.id)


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


def test_food_service_crud_and_missing_ids(store: InMemoryStore) -> None:
    service = InMemoryFoodService(store)
    food_data = FoodCreate(
        name="Oats",
        serving_size="40 g",
        calories_per_serving=150,
        protein_g=5,
        carbs_g=27,
        fat_g=3,
    )
    food = service.create_food(food_data)

    assert service.get_food(food.id) is food
    assert service.list_foods() == [food]
    updated = service.update_food(
        food.id,
        FoodUpdate(
            name="Rolled oats",
            serving_size="1/2 cup",
            calories_per_serving=160,
            protein_g=6,
            carbs_g=28,
            fat_g=3,
        ),
    )
    assert updated.name == "Rolled oats"
    assert updated.calories_per_serving == Decimal(160)

    service.delete_food(food.id)

    assert service.list_foods() == []
    with pytest.raises(NotFoundError):
        service.get_food(food.id)
    with pytest.raises(NotFoundError):
        service.update_food(food.id, FoodUpdate(**food_data.model_dump()))
    with pytest.raises(NotFoundError):
        service.delete_food(food.id)


def test_meal_plan_service_rejects_second_active_plan_and_deleting_nonempty_plan(
    store: InMemoryStore,
) -> None:
    client = create_client(store)
    admin = create_admin(store)
    service = InMemoryMealPlanService(store)
    first_plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=True,
        ),
        admin,
    )
    second_plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 28),
        ),
        admin,
    )

    with pytest.raises(ActiveMealPlanConflictError):
        service.update_meal_plan(
            second_plan.id,
            MealPlanUpdate(
                start_date=date(2026, 2, 1),
                end_date=date(2026, 2, 28),
                is_active=True,
            ),
            admin,
        )

    store.planned_meals[1] = PlannedMeal(
        id=1,
        meal_plan_id=first_plan.id,
        meal_date=date(2026, 1, 10),
        meal_type=MealType.LUNCH,
        status=MealStatus.PLANNED,
    )
    with pytest.raises(MealPlanNotEmptyError):
        service.delete_meal_plan(first_plan.id, admin)


def test_meal_plan_dates_cannot_exclude_existing_meals(store: InMemoryStore) -> None:
    client = create_client(store)
    admin = create_admin(store)
    service = InMemoryMealPlanService(store)
    plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
        ),
        admin,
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
            admin,
        )


def test_meal_plan_read_and_manage_access_is_scoped_to_client_or_assignment(
    store: InMemoryStore,
) -> None:
    client = create_client(store)
    other_client = InMemoryUserService(store).create_user(
        UserCreate(email="other@example.com", full_name="Other Client")
    )
    provider = User(
        id=3,
        email="provider@example.com",
        full_name="A Provider",
        role=Role.PROVIDER,
    )
    store.users[provider.id] = provider
    admin = create_admin(store)
    now = datetime.now(UTC)
    store.provider_clients[1] = ProviderClient(
        id=1,
        provider_id=provider.id,
        client_id=client.id,
        created_at=now,
        updated_at=now,
    )
    service = InMemoryMealPlanService(store)
    plan = service.create_meal_plan(
        MealPlanCreate(
            client_id=client.id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
        ),
        provider,
    )

    assert service.get_meal_plan(plan.id, client) is plan
    assert service.list_meal_plans(provider) == [plan]
    with pytest.raises(NotFoundError):
        service.get_meal_plan(plan.id, other_client)
    with pytest.raises(ForbiddenError):
        service.update_meal_plan(
            plan.id,
            MealPlanUpdate(
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 31),
                is_active=False,
            ),
            other_client,
        )
    assert service.list_meal_plans(admin) == [plan]
