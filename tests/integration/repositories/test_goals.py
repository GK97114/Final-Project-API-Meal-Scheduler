from decimal import Decimal

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.nutrition_goals import NutritionGoal
from app.repositories.goals import GoalRepository
from app.schemas.nutrition_goals import NutritionGoalUpdate

pytestmark = pytest.mark.integration


def test_goal_repository_gets_adds_and_replaces_by_client(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    client_id = repository_users["client"]
    with database_session_factory.begin() as session:
        goals = GoalRepository(session)
        assert goals.get_by_client_id(client_id) is None

        goal = goals.add(
            NutritionGoal(
                client_id=client_id,
                daily_calorie_target=Decimal(2000),
                daily_protein_target_g=Decimal(120),
            )
        )
        assert goals.get_by_client_id(client_id) is goal

        updated = goals.replace(
            goal,
            NutritionGoalUpdate(
                daily_calorie_target=2200,
                daily_protein_target_g=130,
            ),
        )
        assert updated.daily_calorie_target == Decimal("2200.00")
        assert updated.daily_protein_target_g == Decimal("130.00")
