"""Database implementation of the meal service."""

# TODO implement the database-backed meal service here
"""Relational database implementation of meal-plan operations."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import (
    ActiveMealPlanConflictError,
    MealPlanDateConflictError,
    MealPlanNotEmptyError,
    NotFoundError,
)
from app.models.enums import Role
from app.models.meal_plans import MealPlan
from app.repositories.meal_plans import MealPlanRepository
from app.repositories.meals import PlannedMealRepository
from app.repositories.users import UserRepository
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate

from .base import MealPlanService


class DatabaseMealPlanService(MealPlanService):
    """Manage meal plans using SQLAlchemy persistence."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_meal_plans(self) -> list[MealPlan]:
        with self._session_factory() as session:
            return MealPlanRepository(session).list_all()

    def get_meal_plan(self, meal_plan_id: int) -> MealPlan:
        with self._session_factory() as session:
            meal_plan = MealPlanRepository(session).get_by_id(meal_plan_id)
            if meal_plan is None:
                raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
            return meal_plan

    def create_meal_plan(self, meal_plan_create: MealPlanCreate) -> MealPlan:
        try:
            with self._session_factory.begin() as session:
                users = UserRepository(session)
                client = users.get_by_id(meal_plan_create.client_id)
                if client is None or client.role is not Role.CLIENT:
                    raise NotFoundError(
                        f"Client with id {meal_plan_create.client_id} not found"
                    )

                plans = MealPlanRepository(session)
                self._ensure_no_other_active_plan(
                    plans,
                    meal_plan_create.client_id,
                    is_active=meal_plan_create.is_active,
                )
                meal_plan = MealPlan(
                    client_id=meal_plan_create.client_id,
                    start_date=meal_plan_create.start_date,
                    end_date=meal_plan_create.end_date,
                    is_active=meal_plan_create.is_active,
                )
                return plans.add(meal_plan)
        except IntegrityError:
            raise ActiveMealPlanConflictError(
                f"Client with id {meal_plan_create.client_id} already has an active meal plan"
            ) from None

    def update_meal_plan(
        self,
        meal_plan_id: int,
        meal_plan_update: MealPlanUpdate,
    ) -> MealPlan:
        try:
            with self._session_factory.begin() as session:
                plans = MealPlanRepository(session)
                meal_plan = plans.get_by_id(meal_plan_id)
                if meal_plan is None:
                    raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")

                self._ensure_no_other_active_plan(
                    plans,
                    meal_plan.client_id,
                    is_active=meal_plan_update.is_active,
                    exclude_meal_plan_id=meal_plan_id,
                )
                planned_meals = PlannedMealRepository(session).list_by_meal_plan_id(
                    meal_plan_id
                )
                if any(
                    not meal_plan_update.start_date
                    <= meal.meal_date
                    <= meal_plan_update.end_date
                    for meal in planned_meals
                ):
                    raise MealPlanDateConflictError(
                        "Updated plan dates must include all existing planned meal dates"
                    )
                return plans.replace(
                    meal_plan,
                    start_date=meal_plan_update.start_date,
                    end_date=meal_plan_update.end_date,
                    is_active=meal_plan_update.is_active,
                )
        except IntegrityError:
            raise ActiveMealPlanConflictError(
                "Unable to update the meal plan because the client already has an active plan"
            ) from None

    def delete_meal_plan(self, meal_plan_id: int) -> None:
        try:
            with self._session_factory.begin() as session:
                plans = MealPlanRepository(session)
                meal_plan = plans.get_by_id(meal_plan_id)
                if meal_plan is None:
                    raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
                if PlannedMealRepository(session).exists_by_meal_plan_id(meal_plan_id):
                    raise MealPlanNotEmptyError(
                        f"Meal plan with ID {meal_plan_id} still contains planned meals"
                    )
                plans.delete(meal_plan)
        except IntegrityError:
            raise MealPlanNotEmptyError(
                f"Meal plan with ID {meal_plan_id} still contains planned meals"
            ) from None

    @staticmethod
    def _ensure_no_other_active_plan(
        plans: MealPlanRepository,
        client_id: int,
        *,
        is_active: bool,
        exclude_meal_plan_id: int | None = None,
    ) -> None:
        if is_active and plans.get_active_for_client(
            client_id,
            exclude_meal_plan_id=exclude_meal_plan_id,
        ):
            raise ActiveMealPlanConflictError(
                f"Client with id {client_id} already has an active meal plan"
            )
