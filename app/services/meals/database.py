"""Relational database implementation of planned-meal and item operations."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import (
    ForbiddenError,
    FutureMealError,
    InvalidTransitionError,
    MealFinalizedError,
    MealOutsidePlanError,
    MealSlotConflictError,
    NotFoundError,
)
from app.models.enums import MealStatus, Role
from app.models.meal_plans import MealPlan
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.user import User
from app.repositories.foods import FoodRepository
from app.repositories.meal_items import PlannedMealItemRepository
from app.repositories.meal_plans import MealPlanRepository
from app.repositories.meals import PlannedMealRepository
from app.repositories.provider_clients import ProviderClientRepository
from app.schemas.planned_meal_items import (
    PlannedMealItemCreate,
    PlannedMealItemUpdate,
)
from app.schemas.planned_meals import PlannedMealCreate
from app.services.access import (
    require_client_manage_access_database,
    require_client_read_access_database,
)

from .base import PlannedMealService


class DatabasePlannedMealService(PlannedMealService):
    """Manage scheduled meals and their food items using SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_meals(
        self,
        actor: User,
        meal_plan_id: int | None = None,
    ) -> list[PlannedMeal]:
        with self._session_factory() as session:
            meals = PlannedMealRepository(session)
            plans = MealPlanRepository(session)
            if meal_plan_id is not None:
                plan = self._get_plan(plans, meal_plan_id)
                self._require_read_access(session, actor, plan)
                return meals.list_by_meal_plan_id(meal_plan_id)

            if actor.role is Role.ADMIN:
                return meals.list_all()
            if actor.role is Role.CLIENT:
                actor_plans = plans.list_by_client_id(actor.id)
            elif actor.role is Role.PROVIDER:
                assignments = ProviderClientRepository(session).list_by_provider_id(
                    actor.id
                )
                actor_plans = [
                    plan
                    for assignment in assignments
                    for plan in plans.list_by_client_id(assignment.client_id)
                ]
            else:
                raise ForbiddenError("You do not have permission to access meals")
            return [
                meal
                for plan in actor_plans
                for meal in meals.list_by_meal_plan_id(plan.id)
            ]

    def get_meal(self, meal_id: int, actor: User) -> PlannedMeal:
        with self._session_factory() as session:
            meal = self._get_meal(PlannedMealRepository(session), meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_read_access(session, actor, plan)
            return meal

    def create_meal(
        self,
        meal_plan_id: int,
        meal_create: PlannedMealCreate,
        actor: User,
    ) -> PlannedMeal:
        try:
            with self._session_factory.begin() as session:
                plans = MealPlanRepository(session)
                plan = self._get_plan(plans, meal_plan_id)
                self._require_manage_access(session, actor, plan)
                if not plan.start_date <= meal_create.meal_date <= plan.end_date:
                    raise MealOutsidePlanError(
                        "Meal date must fall within the meal plan's date range"
                    )

                meals = PlannedMealRepository(session)
                if meals.get_by_slot(
                    meal_plan_id,
                    meal_create.meal_date,
                    meal_create.meal_type,
                ):
                    raise MealSlotConflictError(
                        "A meal of this type already exists for this plan and date"
                    )
                meal = PlannedMeal(
                    meal_plan_id=meal_plan_id,
                    meal_date=meal_create.meal_date,
                    meal_type=meal_create.meal_type,
                    status=MealStatus.PLANNED,
                )
                return meals.add(meal)
        except IntegrityError:
            raise MealSlotConflictError(
                "A meal of this type already exists for this plan and date"
            ) from None

    def mark_eaten(self, meal_id: int, actor: User) -> PlannedMeal:
        return self._change_status(meal_id, actor, MealStatus.EATEN)

    def mark_skipped(self, meal_id: int, actor: User) -> PlannedMeal:
        return self._change_status(meal_id, actor, MealStatus.SKIPPED)

    def delete_meal(self, meal_id: int, actor: User) -> None:
        with self._session_factory.begin() as session:
            meals = PlannedMealRepository(session)
            meal = self._get_meal(meals, meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_manage_access(session, actor, plan)
            self._require_planned(meal)
            meals.delete(meal)

    def add_item(
        self,
        meal_id: int,
        item_create: PlannedMealItemCreate,
        actor: User,
    ) -> PlannedMealItem:
        with self._session_factory.begin() as session:
            meal = self._get_meal(PlannedMealRepository(session), meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_manage_access(session, actor, plan)
            self._require_planned(meal)
            if FoodRepository(session).get_by_id(item_create.food_id) is None:
                raise NotFoundError(f"Food with id {item_create.food_id} not found")
            item = PlannedMealItem(
                planned_meal_id=meal_id,
                **item_create.model_dump(),
            )
            return PlannedMealItemRepository(session).add(item)

    def update_item(
        self,
        meal_id: int,
        item_id: int,
        item_update: PlannedMealItemUpdate,
        actor: User,
    ) -> PlannedMealItem:
        with self._session_factory.begin() as session:
            meal = self._get_meal(PlannedMealRepository(session), meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_manage_access(session, actor, plan)
            self._require_planned(meal)
            items = PlannedMealItemRepository(session)
            item = items.get_for_meal(meal_id, item_id)
            if item is None:
                raise NotFoundError(
                    f"Meal item with id {item_id} not found for meal {meal_id}"
                )
            if FoodRepository(session).get_by_id(item_update.food_id) is None:
                raise NotFoundError(f"Food with id {item_update.food_id} not found")
            return items.replace(item, item_update)

    def delete_item(self, meal_id: int, item_id: int, actor: User) -> None:
        with self._session_factory.begin() as session:
            meal = self._get_meal(PlannedMealRepository(session), meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_manage_access(session, actor, plan)
            self._require_planned(meal)
            items = PlannedMealItemRepository(session)
            item = items.get_for_meal(meal_id, item_id)
            if item is None:
                raise NotFoundError(
                    f"Meal item with id {item_id} not found for meal {meal_id}"
                )
            items.delete(item)

    def _change_status(
        self,
        meal_id: int,
        actor: User,
        new_status: MealStatus,
    ) -> PlannedMeal:
        with self._session_factory.begin() as session:
            meal = self._get_meal(PlannedMealRepository(session), meal_id)
            plan = self._get_plan(MealPlanRepository(session), meal.meal_plan_id)
            self._require_status_access(actor, plan)
            if meal.status is not MealStatus.PLANNED:
                raise InvalidTransitionError(
                    f"Cannot change meal status from {meal.status.value} to {new_status.value}"
                )
            if (
                new_status is MealStatus.EATEN
                and meal.meal_date > datetime.now(UTC).date()
            ):
                raise FutureMealError("A future meal cannot be marked as eaten")
            meal.status = new_status
            session.flush()
            session.refresh(meal)
            return meal

    @staticmethod
    def _get_plan(repository: MealPlanRepository, meal_plan_id: int) -> MealPlan:
        plan = repository.get_by_id(meal_plan_id)
        if plan is None:
            raise NotFoundError(f"Meal plan with id {meal_plan_id} not found")
        return plan

    @staticmethod
    def _get_meal(repository: PlannedMealRepository, meal_id: int) -> PlannedMeal:
        meal = repository.get_by_id(meal_id)
        if meal is None:
            raise NotFoundError(f"Meal with id {meal_id} not found")
        return meal

    @staticmethod
    def _require_read_access(session: Session, actor: User, plan: MealPlan) -> None:
        require_client_read_access_database(session, actor, plan.client_id)

    @staticmethod
    def _require_manage_access(session: Session, actor: User, plan: MealPlan) -> None:
        require_client_manage_access_database(session, actor, plan.client_id)

    @staticmethod
    def _require_status_access(actor: User, plan: MealPlan) -> None:
        if actor.role is Role.ADMIN:
            return
        if actor.role is Role.CLIENT:
            if actor.id == plan.client_id:
                return
            raise NotFoundError(f"Meal plan with id {plan.id} not found")
        raise ForbiddenError("Only the client or an admin may update meal status")

    @staticmethod
    def _require_planned(meal: PlannedMeal) -> None:
        if meal.status is not MealStatus.PLANNED:
            raise MealFinalizedError(
                f"Items on a {meal.status.value} meal cannot be changed"
            )
