"""Abstract base class for the meal-plan service."""

from abc import ABC, abstractmethod

from app.models.meal_plans import MealPlan
from app.models.user import User
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate


class MealPlanService(ABC):
    """Define the operations for managing meal plans."""

    @abstractmethod
    def list_meal_plans(self, actor: User) -> list[MealPlan]:
        """List all meal plans."""
        ...

    @abstractmethod
    def get_meal_plan(self, meal_plan_id: int, actor: User) -> MealPlan:
        """Retrieve a meal plan by its ID."""
        ...

    @abstractmethod
    def create_meal_plan(
        self, meal_plan_create: MealPlanCreate, actor: User
    ) -> MealPlan:
        """Create a new meal plan."""
        ...

    @abstractmethod
    def update_meal_plan(
        self, meal_plan_id: int, meal_plan_update: MealPlanUpdate, actor: User
    ) -> MealPlan:
        """Update an existing meal plan."""
        ...

    @abstractmethod
    def delete_meal_plan(self, meal_plan_id: int, actor: User) -> None:
        """Delete a meal plan by its ID."""
        ...
