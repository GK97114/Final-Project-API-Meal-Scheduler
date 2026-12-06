"""Database queries and persistence operations for foods."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.planned_meal_items import PlannedMealItem
from app.schemas.food import FoodUpdate


class FoodRepository:
    """Encapsulate SQLAlchemy operations for the food model."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[Food]:
        """Return foods ordered by their primary key."""
        statement = select(Food).order_by(Food.id)
        return list(self.session.scalars(statement).all())

    def get_by_id(self, food_id: int) -> Food | None:
        """Return a food by ID, or None when no such food exists."""
        return self.session.get(Food, food_id)

    def is_used_by_planned_meal(self, food_id: int) -> bool:
        """Return whether any planned meal item references this food."""
        statement = (
            select(PlannedMealItem.id)
            .where(PlannedMealItem.food_id == food_id)
            .limit(1)
        )
        return self.session.scalar(statement) is not None

    def add(self, food: Food) -> Food:
        """Stage a new food and flush to populate generated fields."""
        self.session.add(food)
        self.session.flush()
        return food

    def replace(self, food: Food, food_update: FoodUpdate) -> Food:
        """Copy replacement fields onto an existing food."""
        for field, value in food_update.model_dump().items():
            setattr(food, field, value)
        self.session.flush()
        self.session.refresh(food)
        return food

    def delete(self, food: Food) -> None:
        """Stage food deletion and flush to surface foreign-key violations."""
        self.session.delete(food)
        self.session.flush()
