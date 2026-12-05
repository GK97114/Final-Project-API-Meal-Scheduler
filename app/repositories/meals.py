"""Database queries and persistence operations for planned meals."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import MealType
from app.models.planned_meals import PlannedMeal


class PlannedMealRepository:
    """Encapsulate SQLAlchemy operations for planned meals."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[PlannedMeal]:
        """Return planned meals ordered by their primary key."""
        statement = select(PlannedMeal).order_by(PlannedMeal.id)
        return list(self.session.scalars(statement).all())

    def list_by_meal_plan_id(self, meal_plan_id: int) -> list[PlannedMeal]:
        """Return the meals in a plan ordered by date, type, and ID."""
        statement = (
            select(PlannedMeal)
            .where(PlannedMeal.meal_plan_id == meal_plan_id)
            .order_by(
                PlannedMeal.meal_date,
                PlannedMeal.meal_type,
                PlannedMeal.id,
            )
        )
        return list(self.session.scalars(statement).all())

    def exists_by_meal_plan_id(self, meal_plan_id: int) -> bool:
        """Return whether a plan contains at least one planned meal."""
        statement = (
            select(PlannedMeal.id)
            .where(PlannedMeal.meal_plan_id == meal_plan_id)
            .limit(1)
        )
        return self.session.scalar(statement) is not None

    def get_by_id(self, meal_id: int) -> PlannedMeal | None:
        """Return a planned meal by ID, or None when absent."""
        return self.session.get(PlannedMeal, meal_id)

    def get_by_slot(
        self,
        meal_plan_id: int,
        meal_date: date,
        meal_type: MealType,
    ) -> PlannedMeal | None:
        """Return the meal occupying a plan/date/type slot, if present."""
        statement = select(PlannedMeal).where(
            PlannedMeal.meal_plan_id == meal_plan_id,
            PlannedMeal.meal_date == meal_date,
            PlannedMeal.meal_type == meal_type,
        )
        return self.session.scalar(statement)

    def add(self, meal: PlannedMeal) -> PlannedMeal:
        """Stage a planned meal and flush generated fields."""
        self.session.add(meal)
        self.session.flush()
        return meal

    def delete(self, meal: PlannedMeal) -> None:
        """Stage deletion and flush to apply database constraints/cascades."""
        self.session.delete(meal)
        self.session.flush()
