"""Abstract base class for the food service."""

from abc import ABC, abstractmethod

from app.models.food import Food
from app.schemas.food import FoodCreate, FoodUpdate


class FoodService(ABC):
    """Define the operations for the food service."""

    @abstractmethod
    def list_foods(self) -> list[Food]:
        """List food items."""
        ...

    @abstractmethod
    def create_food(self, food_create: FoodCreate) -> Food:
        """Create a new food item."""
        ...

    @abstractmethod
    def get_food(self, food_id: int) -> Food:
        """Retrieve a food item by its ID."""
        ...

    @abstractmethod
    def update_food(self, food_id: int, food_update: FoodUpdate) -> Food:
        """Update an existing food item."""
        ...

    @abstractmethod
    def delete_food(self, food_id: int) -> None:
        """Delete a food item by its ID."""
        ...
