"""Database queries and persistence operations for nutrition goals."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.nutrition_goals import NutritionGoal
from app.schemas.nutrition_goals import NutritionGoalUpdate


class GoalRepository:
    """Encapsulate SQLAlchemy operations for nutrition goals."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_client_id(self, client_id: int) -> NutritionGoal | None:
        """Return the current nutrition goal for a client, if present."""
        statement = select(NutritionGoal).where(NutritionGoal.client_id == client_id)
        return self.session.scalar(statement)

    def add(self, goal: NutritionGoal) -> NutritionGoal:
        """Stage a new goal and flush to populate generated fields."""
        self.session.add(goal)
        self.session.flush()
        return goal

    def replace(
        self,
        goal: NutritionGoal,
        goal_update: NutritionGoalUpdate,
    ) -> NutritionGoal:
        """Copy replacement fields onto an existing nutrition goal."""
        for field, value in goal_update.model_dump().items():
            setattr(goal, field, value)
        self.session.flush()
        self.session.refresh(goal)
        return goal
