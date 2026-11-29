"""In-memory implementation of planned-meal and meal-item operations."""

from datetime import UTC, datetime

from app.exceptions import (
    ForbiddenError,
    FutureMealError,
    InvalidTransitionError,
    MealFinalizedError,
    MealOutsidePlanError,
    MealSlotConflictError,
    NotFoundError,
)
from app.in_memory_store import InMemoryStore
from app.models.enums import MealStatus, Role
from app.models.meal_plans import MealPlan
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.user import User
from app.schemas.planned_meal_items import (
    PlannedMealItemCreate,
    PlannedMealItemUpdate,
)
from app.schemas.planned_meals import PlannedMealCreate
from app.services.access import (
    require_client_manage_access,
    require_client_read_access,
)

from .base import PlannedMealService


class InMemoryPlannedMealService(PlannedMealService):
    """Manage planned meals and their items using the shared in-memory store."""

    def __init__(self, store: InMemoryStore):
        self.store = store

    def list_meals(
        self,
        actor: User,
        meal_plan_id: int | None = None,
    ) -> list[PlannedMeal]:
        with self.store.lock:
            if meal_plan_id is not None:
                plan = self._get_plan(meal_plan_id)
                self._require_read_access(actor, plan)
                return self._meals_for_plan(meal_plan_id)

            visible_meals: list[PlannedMeal] = []
            for meal in self.store.planned_meals.values():
                plan = self.store.meal_plans.get(meal.meal_plan_id)
                if plan is not None and self._can_read(actor, plan):
                    visible_meals.append(meal)
            return visible_meals

    def get_meal(self, meal_id: int, actor: User) -> PlannedMeal:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            self._require_read_access(actor, self._get_plan(meal.meal_plan_id))
            return meal

    def create_meal(
        self,
        meal_plan_id: int,
        meal_create: PlannedMealCreate,
        actor: User,
    ) -> PlannedMeal:
        with self.store.lock:
            plan = self._get_plan(meal_plan_id)
            self._require_manage_access(actor, plan)
            if not plan.start_date <= meal_create.meal_date <= plan.end_date:
                raise MealOutsidePlanError(
                    "Meal date must fall within the meal plan's date range"
                )
            if any(
                meal.meal_plan_id == meal_plan_id
                and meal.meal_date == meal_create.meal_date
                and meal.meal_type == meal_create.meal_type
                for meal in self.store.planned_meals.values()
            ):
                raise MealSlotConflictError(
                    "A meal of this type already exists for this plan and date"
                )

            meal_id = max(self.store.planned_meals.keys(), default=0) + 1
            now = datetime.now(UTC)
            meal = PlannedMeal(
                id=meal_id,
                meal_plan_id=meal_plan_id,
                meal_date=meal_create.meal_date,
                meal_type=meal_create.meal_type,
                status=MealStatus.PLANNED,
                created_at=now,
                updated_at=now,
            )
            self.store.planned_meals[meal_id] = meal
            return meal

    def mark_eaten(self, meal_id: int, actor: User) -> PlannedMeal:
        return self._change_status(meal_id, actor, MealStatus.EATEN)

    def mark_skipped(self, meal_id: int, actor: User) -> PlannedMeal:
        return self._change_status(meal_id, actor, MealStatus.SKIPPED)

    def delete_meal(self, meal_id: int, actor: User) -> None:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            plan = self._get_plan(meal.meal_plan_id)
            self._require_manage_access(actor, plan)
            self._require_planned(meal)
            for item_id, item in list(self.store.planned_meal_items.items()):
                if item.planned_meal_id == meal_id:
                    del self.store.planned_meal_items[item_id]
            del self.store.planned_meals[meal_id]

    def add_item(
        self,
        meal_id: int,
        item_create: PlannedMealItemCreate,
        actor: User,
    ) -> PlannedMealItem:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            self._require_manage_access(actor, self._get_plan(meal.meal_plan_id))
            self._require_planned(meal)
            if item_create.food_id not in self.store.foods:
                raise NotFoundError(f"Food with id {item_create.food_id} not found")

            item_id = max(self.store.planned_meal_items.keys(), default=0) + 1
            now = datetime.now(UTC)
            item = PlannedMealItem(
                id=item_id,
                planned_meal_id=meal_id,
                created_at=now,
                updated_at=now,
                **item_create.model_dump(),
            )
            self.store.planned_meal_items[item_id] = item
            return item

    def update_item(
        self,
        meal_id: int,
        item_id: int,
        item_update: PlannedMealItemUpdate,
        actor: User,
    ) -> PlannedMealItem:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            self._require_manage_access(actor, self._get_plan(meal.meal_plan_id))
            self._require_planned(meal)
            item = self._get_item(meal_id, item_id)
            if item_update.food_id not in self.store.foods:
                raise NotFoundError(f"Food with id {item_update.food_id} not found")
            for field, value in item_update.model_dump(exclude_unset=True).items():
                setattr(item, field, value)
            item.updated_at = datetime.now(UTC)
            return item

    def delete_item(self, meal_id: int, item_id: int, actor: User) -> None:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            self._require_manage_access(actor, self._get_plan(meal.meal_plan_id))
            self._require_planned(meal)
            self._get_item(meal_id, item_id)
            del self.store.planned_meal_items[item_id]

    def _change_status(
        self,
        meal_id: int,
        actor: User,
        new_status: MealStatus,
    ) -> PlannedMeal:
        with self.store.lock:
            meal = self._get_meal(meal_id)
            plan = self._get_plan(meal.meal_plan_id)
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
            meal.updated_at = datetime.now(UTC)
            return meal

    def _get_plan(self, meal_plan_id: int) -> MealPlan:
        plan = self.store.meal_plans.get(meal_plan_id)
        if plan is None:
            raise NotFoundError(f"Meal plan with id {meal_plan_id} not found")
        return plan

    def _get_meal(self, meal_id: int) -> PlannedMeal:
        meal = self.store.planned_meals.get(meal_id)
        if meal is None:
            raise NotFoundError(f"Meal with id {meal_id} not found")
        return meal

    def _get_item(self, meal_id: int, item_id: int) -> PlannedMealItem:
        item = self.store.planned_meal_items.get(item_id)
        if item is None or item.planned_meal_id != meal_id:
            raise NotFoundError(
                f"Meal item with id {item_id} not found for meal {meal_id}"
            )
        return item

    def _meals_for_plan(self, meal_plan_id: int) -> list[PlannedMeal]:
        return [
            meal
            for meal in self.store.planned_meals.values()
            if meal.meal_plan_id == meal_plan_id
        ]

    def _can_read(self, actor: User, plan: MealPlan) -> bool:
        if actor.role is Role.ADMIN:
            return True
        if actor.role is Role.CLIENT:
            return actor.id == plan.client_id
        if actor.role is Role.PROVIDER:
            return any(
                assignment.provider_id == actor.id
                and assignment.client_id == plan.client_id
                for assignment in self.store.provider_clients.values()
            )
        return False

    def _require_read_access(self, actor: User, plan: MealPlan) -> None:
        require_client_read_access(self.store, actor, plan.client_id)

    def _require_manage_access(self, actor: User, plan: MealPlan) -> None:
        require_client_manage_access(self.store, actor, plan.client_id)

    def _require_status_access(self, actor: User, plan: MealPlan) -> None:
        if actor.role is Role.ADMIN:
            return
        if actor.role is Role.CLIENT:
            if actor.id == plan.client_id:
                return
            raise NotFoundError(f"Meal plan with id {plan.id} not found")
        raise ForbiddenError("Only the client or an admin may update meal status")

    def _require_planned(self, meal: PlannedMeal) -> None:
        if meal.status is not MealStatus.PLANNED:
            raise MealFinalizedError(
                f"Items on a {meal.status.value} meal cannot be changed"
            )
