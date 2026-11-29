"""Abstract interface for planned-meal and meal-item operations."""

from abc import ABC, abstractmethod

from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.user import User
from app.schemas.planned_meal_items import (
    PlannedMealItemCreate,
    PlannedMealItemUpdate,
)
from app.schemas.planned_meals import PlannedMealCreate


class PlannedMealService(ABC):
    """Define operations for scheduled meals and their food items."""

    @abstractmethod
    def list_meals(
        self, actor: User, meal_plan_id: int | None = None
    ) -> list[PlannedMeal]:
        """List meals visible to the actor, optionally filtered by plan."""
        ...

    @abstractmethod
    def get_meal(self, meal_id: int, actor: User) -> PlannedMeal:
        """Retrieve a meal visible to the actor."""
        ...

    @abstractmethod
    def create_meal(
        self,
        meal_plan_id: int,
        meal_create: PlannedMealCreate,
        actor: User,
    ) -> PlannedMeal:
        """Add a scheduled meal to a meal plan."""
        ...

    @abstractmethod
    def mark_eaten(self, meal_id: int, actor: User) -> PlannedMeal:
        """Mark an owned meal as eaten."""
        ...

    @abstractmethod
    def mark_skipped(self, meal_id: int, actor: User) -> PlannedMeal:
        """Mark an owned meal as skipped."""
        ...

    @abstractmethod
    def delete_meal(self, meal_id: int, actor: User) -> None:
        """Delete a planned meal and its items."""
        ...

    @abstractmethod
    def add_item(
        self,
        meal_id: int,
        item_create: PlannedMealItemCreate,
        actor: User,
    ) -> PlannedMealItem:
        """Add a food item to a planned meal."""
        ...

    @abstractmethod
    def update_item(
        self,
        meal_id: int,
        item_id: int,
        item_update: PlannedMealItemUpdate,
        actor: User,
    ) -> PlannedMealItem:
        """Update an item on a planned meal."""
        ...

    @abstractmethod
    def delete_item(self, meal_id: int, item_id: int, actor: User) -> None:
        """Remove an item from a planned meal."""
        ...
