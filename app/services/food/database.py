"""Relational database implementation of the food service."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import FoodInUseError, NotFoundError
from app.models.food import Food
from app.repositories.foods import FoodRepository
from app.schemas.food import FoodCreate, FoodUpdate

from .base import FoodService


class DatabaseFoodService(FoodService):
    """Implement food operations using SQLAlchemy persistence."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_foods(self) -> list[Food]:
        with self._session_factory() as session:
            return FoodRepository(session).list_all()

    def get_food(self, food_id: int) -> Food:
        with self._session_factory() as session:
            food = FoodRepository(session).get_by_id(food_id)
            if food is None:
                raise NotFoundError(f"Food with id {food_id} not found")
            return food

    def create_food(self, food_create: FoodCreate) -> Food:
        with self._session_factory.begin() as session:
            food = Food(owner_id=None, **food_create.model_dump())
            return FoodRepository(session).add(food)

    def update_food(self, food_id: int, food_update: FoodUpdate) -> Food:
        with self._session_factory.begin() as session:
            foods = FoodRepository(session)
            food = foods.get_by_id(food_id)
            if food is None:
                raise NotFoundError(f"Food with id {food_id} not found")
            return foods.replace(food, food_update)

    def delete_food(self, food_id: int) -> None:
        try:
            with self._session_factory.begin() as session:
                foods = FoodRepository(session)
                food = foods.get_by_id(food_id)
                if food is None:
                    raise NotFoundError(f"Food with id {food_id} not found")
                if foods.is_used_by_planned_meal(food_id):
                    raise FoodInUseError(
                        f"Food with id {food_id} is used by a planned meal and cannot be deleted."
                    )
                foods.delete(food)
        except IntegrityError:
            raise FoodInUseError(
                f"Food with id {food_id} is referenced and cannot be deleted."
            ) from None
