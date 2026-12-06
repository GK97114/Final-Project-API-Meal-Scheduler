from datetime import date

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.meal_plans import MealPlan
from app.repositories.meal_plans import MealPlanRepository

pytestmark = pytest.mark.integration


def test_meal_plan_repository_filters_orders_updates_and_deletes(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    client_id = repository_users["client"]
    second_client_id = repository_users["second_client"]
    with database_session_factory.begin() as session:
        plans = MealPlanRepository(session)
        first = plans.add(
            MealPlan(
                client_id=client_id,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 31),
                is_active=True,
            )
        )
        other_client_plan = plans.add(
            MealPlan(
                client_id=second_client_id,
                start_date=date(2026, 2, 1),
                end_date=date(2026, 2, 28),
                is_active=False,
            )
        )
        first_id = first.id
        assert plans.get_by_id(first_id) is first
        assert plans.get_by_id(99999) is None
        assert plans.list_all() == [first, other_client_plan]
        assert plans.list_by_client_id(client_id) == [first]
        assert plans.get_active_for_client(client_id) is first
        assert (
            plans.get_active_for_client(
                client_id,
                exclude_meal_plan_id=first_id,
            )
            is None
        )

        updated = plans.replace(
            first,
            start_date=date(2026, 1, 5),
            end_date=date(2026, 2, 5),
            is_active=False,
        )
        assert updated.start_date == date(2026, 1, 5)
        assert updated.end_date == date(2026, 2, 5)
        assert updated.is_active is False

        plans.delete(other_client_plan)
        assert plans.get_by_id(other_client_plan.id) is None
