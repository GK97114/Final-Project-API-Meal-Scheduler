from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.enums import MealType
from app.models.food import Food
from app.models.meal_plans import MealPlan
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.repositories.foods import FoodRepository
from app.schemas.food import FoodUpdate

pytestmark = pytest.mark.integration


def create_food(name: str = "Oats") -> Food:
    return Food(
        name=name,
        serving_size="40 g",
        calories_per_serving=Decimal(150),
        protein_g=Decimal(5),
        carbs_g=Decimal(27),
        fat_g=Decimal(3),
    )


def test_food_repository_queries_replaces_checks_usage_and_deletes(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    with database_session_factory.begin() as session:
        foods = FoodRepository(session)
        first = foods.add(create_food("Oats"))
        second = foods.add(create_food("Rice"))
        first_id = first.id
        second_id = second.id
        assert foods.get_by_id(first_id) is first
        assert foods.get_by_id(99999) is None
        assert foods.list_all() == [first, second]
        assert not foods.is_used_by_planned_meal(first_id)

        updated = foods.replace(
            first,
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

        client_id = repository_users["client"]
        plan = MealPlan(
            client_id=client_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=False,
        )
        session.add(plan)
        session.flush()
        meal = PlannedMeal(
            meal_plan_id=plan.id,
            meal_date=date(2026, 1, 15),
            meal_type=MealType.LUNCH,
        )
        session.add(meal)
        session.flush()
        session.add(
            PlannedMealItem(
                planned_meal_id=meal.id,
                food_id=first_id,
                servings=Decimal(1),
            )
        )
        session.flush()

        assert foods.is_used_by_planned_meal(first_id)
        foods.delete(second)
        assert foods.get_by_id(second_id) is None
