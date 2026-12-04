"""Database queries and persistence operations for nutrition goals."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.nutrition_goals import NutritionGoal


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
