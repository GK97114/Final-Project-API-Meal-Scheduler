from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.enums import MealType
from app.models.food import Food
from app.models.meal_plans import MealPlan
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.repositories.meal_items import PlannedMealItemRepository
from app.schemas.planned_meal_items import PlannedMealItemUpdate

pytestmark = pytest.mark.integration


def test_meal_item_repository_scopes_reads_and_updates_items(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    client_id = repository_users["client"]
    with database_session_factory.begin() as session:
        food = Food(
            name="Oats",
            serving_size="40 g",
            calories_per_serving=150,
            protein_g=5,
            carbs_g=27,
            fat_g=3,
        )
        plan = MealPlan(
            client_id=client_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=False,
        )
        session.add_all([food, plan])
        session.flush()
        meal = PlannedMeal(
            meal_plan_id=plan.id,
            meal_date=date(2026, 1, 10),
            meal_type=MealType.BREAKFAST,
        )
        other_meal = PlannedMeal(
            meal_plan_id=plan.id,
            meal_date=date(2026, 1, 10),
            meal_type=MealType.LUNCH,
        )
        session.add_all([meal, other_meal])
        session.flush()

        items = PlannedMealItemRepository(session)
        first = items.add(
            PlannedMealItem(
                planned_meal_id=meal.id,
                food_id=food.id,
                servings=Decimal("1.000"),
            )
        )
        second = items.add(
            PlannedMealItem(
                planned_meal_id=meal.id,
                food_id=food.id,
                servings=Decimal("2.000"),
            )
        )
        other_meal_item = items.add(
            PlannedMealItem(
                planned_meal_id=other_meal.id,
                food_id=food.id,
                servings=Decimal("3.000"),
            )
        )

        assert items.list_by_meal_id(meal.id) == [first, second]
        assert items.list_by_meal_id(99999) == []
        assert items.get_by_id(first.id) is first
        assert items.get_by_id(99999) is None
        assert items.get_for_meal(meal.id, first.id) is first
        assert items.get_for_meal(meal.id, other_meal_item.id) is None

        updated = items.replace(
            first,
            PlannedMealItemUpdate(food_id=food.id, servings=Decimal("1.500")),
        )
        assert updated.servings == Decimal("1.500")

        items.delete(second)
        assert items.get_by_id(second.id) is None
