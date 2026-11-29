"""Abstract interface for nutrition-goal operations."""

from abc import ABC, abstractmethod

from app.models.nutrition_goals import NutritionGoal
from app.models.user import User
from app.schemas.nutrition_goals import NutritionGoalUpdate


class GoalService(ABC):
    """Define operations for reading and setting a client's current nutrition goal."""

    @abstractmethod
    def get_goal(self, client_id: int, actor: User) -> NutritionGoal:
        """Retrieve the current nutrition goal for a client."""
        ...

    @abstractmethod
    def set_goal(
        self,
        client_id: int,
        goal_update: NutritionGoalUpdate,
        actor: User,
    ) -> NutritionGoal:
        """Create or replace a client's current nutrition goal."""
        ...
