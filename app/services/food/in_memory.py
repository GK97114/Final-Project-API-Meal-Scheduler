"""In-memory implementation of the food service."""

from datetime import UTC, datetime

from app.exceptions import FoodInUseError, NotFoundError
from app.in_memory_store import InMemoryStore
from app.models.food import Food
from app.schemas.food import FoodCreate, FoodUpdate

from .base import FoodService


class InMemoryFoodService(FoodService):
    """Implement food service using in-memory storage."""

    def __init__(self, store: InMemoryStore):
        self.store = store

    def list_foods(self) -> list[Food]:
        with self.store.lock:
            return list(self.store.foods.values())

    def get_food(self, food_id: int) -> Food:
        with self.store.lock:
            food = self.store.foods.get(food_id)
            if not food:
                raise NotFoundError(f"Food with id {food_id} not found")
            return food

    def create_food(self, food_create: FoodCreate) -> Food:
        with self.store.lock:
            food_id = max(self.store.foods.keys(), default=0) + 1
            now = datetime.now(UTC)
            food = Food(
                id=food_id,
                owner_id=None,
                created_at=now,
                updated_at=now,
                **food_create.model_dump(),
            )
            self.store.foods[food_id] = food
            return food

    def update_food(self, food_id: int, food_update: FoodUpdate) -> Food:
        with self.store.lock:
            food = self.store.foods.get(food_id)
            if not food:
                raise NotFoundError(f"Food with id {food_id} not found")
            for field, value in food_update.model_dump(exclude_unset=True).items():
                setattr(food, field, value)
            food.updated_at = datetime.now(UTC)
            return food

    def delete_food(self, food_id: int) -> None:
        with self.store.lock:
            if food_id not in self.store.foods:
                raise NotFoundError(f"Food with id {food_id} not found")
            if any(
                item.food_id == food_id
                for item in self.store.planned_meal_items.values()
            ):
                raise FoodInUseError(
                    f"Food with id {food_id} is used by a planned meal and cannot be deleted."
                )
            del self.store.foods[food_id]
