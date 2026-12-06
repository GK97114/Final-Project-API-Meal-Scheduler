from datetime import date

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.enums import MealType
from app.models.meal_plans import MealPlan
from app.models.planned_meals import PlannedMeal
from app.repositories.meals import PlannedMealRepository

pytestmark = pytest.mark.integration


def test_planned_meal_repository_queries_by_plan_slot_and_existence(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    client_id = repository_users["client"]
    with database_session_factory.begin() as session:
        plan = MealPlan(
            client_id=client_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            is_active=False,
        )
        session.add(plan)
        session.flush()
        meals = PlannedMealRepository(session)
        dinner = meals.add(
            PlannedMeal(
                meal_plan_id=plan.id,
                meal_date=date(2026, 1, 10),
                meal_type=MealType.DINNER,
            )
        )
        breakfast = meals.add(
            PlannedMeal(
                meal_plan_id=plan.id,
                meal_date=date(2026, 1, 10),
                meal_type=MealType.BREAKFAST,
            )
        )
        next_day = meals.add(
            PlannedMeal(
                meal_plan_id=plan.id,
                meal_date=date(2026, 1, 11),
                meal_type=MealType.LUNCH,
            )
        )

        assert meals.list_all() == [dinner, breakfast, next_day]
        assert meals.list_by_meal_plan_id(plan.id) == [breakfast, dinner, next_day]
        assert meals.exists_by_meal_plan_id(plan.id)
        assert not meals.exists_by_meal_plan_id(99999)
        assert meals.get_by_id(dinner.id) is dinner
        assert meals.get_by_id(99999) is None
        assert (
            meals.get_by_slot(plan.id, date(2026, 1, 10), MealType.BREAKFAST)
            is breakfast
        )
        assert meals.get_by_slot(plan.id, date(2026, 1, 10), MealType.SNACK) is None

        meals.delete(next_day)
        assert meals.get_by_id(next_day.id) is None
