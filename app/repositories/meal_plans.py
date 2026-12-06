"""Database queries and persistence operations for meal plans."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.meal_plans import MealPlan


class MealPlanRepository:
    """Encapsulate SQLAlchemy operations for meal plans."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[MealPlan]:
        """Return meal plans ordered by their primary key."""
        statement = select(MealPlan).order_by(MealPlan.id)
        return list(self.session.scalars(statement).all())

    def list_by_client_id(self, client_id: int) -> list[MealPlan]:
        """Return meal plans owned by one client, ordered by primary key."""
        statement = (
            select(MealPlan)
            .where(MealPlan.client_id == client_id)
            .order_by(MealPlan.id)
        )
        return list(self.session.scalars(statement).all())

    def get_by_id(self, meal_plan_id: int) -> MealPlan | None:
        """Return a meal plan by ID, or None when absent."""
        return self.session.get(MealPlan, meal_plan_id)

    def get_active_for_client(
        self,
        client_id: int,
        *,
        exclude_meal_plan_id: int | None = None,
    ) -> MealPlan | None:
        """Return an active plan for a client, optionally excluding one plan."""
        statement = select(MealPlan).where(
            MealPlan.client_id == client_id,
            MealPlan.is_active.is_(True),
        )
        if exclude_meal_plan_id is not None:
            statement = statement.where(MealPlan.id != exclude_meal_plan_id)
        return self.session.scalar(statement)

    def replace(
        self,
        meal_plan: MealPlan,
        *,
        start_date: date,
        end_date: date,
        is_active: bool,
    ) -> MealPlan:
        """Replace mutable plan fields and flush changes."""
        meal_plan.start_date = start_date
        meal_plan.end_date = end_date
        meal_plan.is_active = is_active
        self.session.flush()
        self.session.refresh(meal_plan)
        return meal_plan

    def add(self, meal_plan: MealPlan) -> MealPlan:
        """Stage a new meal plan and flush generated fields."""
        self.session.add(meal_plan)
        self.session.flush()
        return meal_plan

    def delete(self, meal_plan: MealPlan) -> None:
        """Stage deletion and flush to surface dependent-meal constraints."""
        self.session.delete(meal_plan)
        self.session.flush()
