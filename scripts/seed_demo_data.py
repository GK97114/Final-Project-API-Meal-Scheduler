"""Seed repeatable local demo data into the PostgreSQL app_db database."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import models as _models  # noqa: F401
from app.config import Settings, StorageBackend
from app.database.session import create_database
from app.models.base import Base
from app.models.enums import MealType, Role
from app.models.food import Food
from app.models.meal_plans import MealPlan
from app.models.nutrition_goals import NutritionGoal
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.provider_clients import ProviderClient
from app.models.user import User

SEED_BRAND = "Demo Seed"


def _record_created(created: dict[str, int], record_type: str) -> None:
    created[record_type] += 1


def _get_or_create_user(
    session: Session,
    created: dict[str, int],
    email: str,
    full_name: str,
    role: Role,
) -> User:
    user = session.scalar(select(User).where(User.email == email))
    if user is not None:
        if user.role is not role:
            raise ValueError(
                f"Seed user {email} has role {user.role.value!r}; "
                f"expected {role.value!r}."
            )
        return user

    user = User(email=email, full_name=full_name, role=role)
    session.add(user)
    session.flush()
    _record_created(created, "users")
    return user


def _get_or_create_food(
    session: Session,
    created: dict[str, int],
    name: str,
    serving_size: str,
    calories: str,
    protein: str,
    carbs: str,
    fat: str,
) -> Food:
    food = session.scalar(
        select(Food).where(
            Food.owner_id.is_(None),
            Food.name == name,
            Food.brand == SEED_BRAND,
        )
    )
    if food is not None:
        return food

    food = Food(
        owner_id=None,
        name=name,
        brand=SEED_BRAND,
        serving_size=serving_size,
        calories_per_serving=Decimal(calories),
        protein_g=Decimal(protein),
        carbs_g=Decimal(carbs),
        fat_g=Decimal(fat),
    )
    session.add(food)
    session.flush()
    _record_created(created, "foods")
    return food


def _get_or_create_meal(
    session: Session,
    created: dict[str, int],
    plan: MealPlan,
    meal_type: MealType,
) -> PlannedMeal:
    meal = session.scalar(
        select(PlannedMeal).where(
            PlannedMeal.meal_plan_id == plan.id,
            PlannedMeal.meal_date == plan.start_date,
            PlannedMeal.meal_type == meal_type,
        )
    )
    if meal is not None:
        return meal

    meal = PlannedMeal(
        meal_plan_id=plan.id,
        meal_date=plan.start_date,
        meal_type=meal_type,
    )
    session.add(meal)
    session.flush()
    _record_created(created, "meals")
    return meal


def _get_or_create_meal_item(
    session: Session,
    created: dict[str, int],
    meal: PlannedMeal,
    food: Food,
) -> None:
    item = session.scalar(
        select(PlannedMealItem).where(
            PlannedMealItem.planned_meal_id == meal.id,
            PlannedMealItem.food_id == food.id,
        )
    )
    if item is not None:
        return

    session.add(
        PlannedMealItem(
            planned_meal_id=meal.id,
            food_id=food.id,
            servings=Decimal("1.000"),
        )
    )
    _record_created(created, "meal items")


def _seed(session: Session) -> tuple[dict[str, int], dict[str, int]]:
    created = {
        "users": 0,
        "assignments": 0,
        "foods": 0,
        "goals": 0,
        "meal plans": 0,
        "meals": 0,
        "meal items": 0,
    }

    admin = _get_or_create_user(
        session, created, "demo-admin@example.com", "Demo Admin", Role.ADMIN
    )
    provider = _get_or_create_user(
        session, created, "demo-provider@example.com", "Demo Provider", Role.PROVIDER
    )
    client = _get_or_create_user(
        session, created, "demo-client@example.com", "Demo Client", Role.CLIENT
    )
    _get_or_create_user(
        session,
        created,
        "demo-unassigned-client@example.com",
        "Demo Unassigned Client",
        Role.CLIENT,
    )

    assignment = session.scalar(
        select(ProviderClient).where(
            ProviderClient.provider_id == provider.id,
            ProviderClient.client_id == client.id,
        )
    )
    if assignment is None:
        session.add(ProviderClient(provider_id=provider.id, client_id=client.id))
        _record_created(created, "assignments")

    oats = _get_or_create_food(
        session,
        created,
        "Demo Oatmeal",
        "1 cup",
        "150",
        "5",
        "27",
        "3",
    )
    yogurt = _get_or_create_food(
        session,
        created,
        "Demo Greek Yogurt",
        "170 g",
        "100",
        "17",
        "6",
        "0",
    )

    goal = session.scalar(
        select(NutritionGoal).where(NutritionGoal.client_id == client.id)
    )
    if goal is None:
        session.add(
            NutritionGoal(
                client_id=client.id,
                daily_calorie_target=Decimal(2000),
                daily_protein_target_g=Decimal(120),
            )
        )
        _record_created(created, "goals")

    plan = session.scalar(
        select(MealPlan).where(
            MealPlan.client_id == client.id,
            MealPlan.is_active.is_(True),
        )
    )
    if plan is None:
        start_date = date.today()
        plan = MealPlan(
            client_id=client.id,
            start_date=start_date,
            end_date=start_date + timedelta(days=13),
            is_active=True,
        )
        session.add(plan)
        session.flush()
        _record_created(created, "meal plans")

    breakfast = _get_or_create_meal(session, created, plan, MealType.BREAKFAST)
    lunch = _get_or_create_meal(session, created, plan, MealType.LUNCH)
    _get_or_create_meal_item(session, created, breakfast, oats)
    _get_or_create_meal_item(session, created, lunch, yogurt)

    user_ids = {
        "ADMIN_TEST_USER_ID": admin.id,
        "PROVIDER_TEST_USER_ID": provider.id,
        "CLIENT_TEST_USER_ID": client.id,
    }
    return created, user_ids


def main() -> None:
    """Create missing demo rows in the configured local app_db database."""
    settings = Settings()
    if settings.storage_backend is not StorageBackend.DATABASE:
        raise SystemExit("Set STORAGE_BACKEND=database in .env before seeding.")
    if settings.database_url is None:
        raise SystemExit("Set DATABASE_URL in .env before seeding.")

    database_url = make_url(settings.database_url)
    if database_url.get_backend_name() != "postgresql":
        raise SystemExit("The demo seeder requires a PostgreSQL DATABASE_URL.")
    if database_url.database != "app_db":
        raise SystemExit(
            "The demo seeder only writes to the development database named app_db; "
            f"refusing to seed {database_url.database!r}."
        )

    database = create_database(settings)
    try:
        Base.metadata.create_all(bind=database.engine)
        with database.session_factory.begin() as session:
            created, user_ids = _seed(session)
    finally:
        database.engine.dispose()

    print(f"Seeded PostgreSQL database {database_url.database!r}.")
    print("Created records:")
    for record_type, count in created.items():
        print(f"  {record_type}: {count}")
    print("Use these user IDs in .env for the static bearer tokens:")
    for setting, user_id in user_ids.items():
        print(f"  {setting}={user_id}")


if __name__ == "__main__":
    main()
