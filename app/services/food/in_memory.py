"""In-memory implementation of the food service."""

# Create exceptions for buisness logic errors and import them here
from app.exceptions import NotFoundError, ConflictError, FoodInUseError

from app.in_memory_store import InMemoryStore
from app.models.food import Food
from app.schemas.food import FoodCreate, FoodUpdate
from .base import FoodService

class InMemoryFoodService(FoodService):
    """Impliment food service using in-memory storage."""

    def __init__(self, store: InMemoryStore):
        self.store = store

    def list_foods(self) -> list[Food]:
        with self.store.lock:
            return list(self.store.food.values())

    def get_food(self, food_id: int) -> Food:
        with self.store.lock:
            food = self.store.food.get(food_id)
            if not food:
                raise NotFoundError(f"Food with id {food_id} not found")
            return food

    def create_food(self, food_create: FoodCreate) -> Food:
        with self.store.lock:
            food_id = max(self.store.food.keys(), default=0) + 1
            food = Food(id=food_id, **food_create.dict())
            self.store.food[food_id] = food
            return food

    def update_food(self, food_id: int, food_update: FoodUpdate) -> Food:
        with self.store.lock:
            food = self.store.food.get(food_id)
            if not food:
                raise NotFoundError(f"Food with id {food_id} not found")
            updated_food = food.copy(update=food_update.dict(exclude_unset=True))
            self.store.food[food_id] = updated_food
            return updated_food

    def delete_food(self, food_id: int) -> None:
        with self.store.lock:
            if food_id not in self.store.food:
                raise NotFoundError(f"Food with id {food_id} not found")
            # Check if the food is in use before deleting
            if any(
                item.food_id == food_id
                for item in self.store.planned_meal_items.values()
            ):
                raise FoodInUseError(f"Food with id {food_id} is used by a planned meal and cannot be deleted.")
            del self.store.food[food_id]