"""In-memory implementation of the meal-plan service."""

from datetime import UTC, datetime

from app.exceptions import (
    ActiveMealPlanConflictError,
    ForbiddenError,
    MealPlanDateConflictError,
    MealPlanNotEmptyError,
    NotFoundError,
)
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.meal_plans import MealPlan
from app.models.user import User
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate
from app.services.access import require_client_manage_access, require_client_read_access

from .base import MealPlanService


class InMemoryMealPlanService(MealPlanService):
    """Implement meal-plan operations using in-memory storage."""

    def __init__(self, store: InMemoryStore):
        self.store = store

    def list_meal_plans(self, actor: User) -> list[MealPlan]:
        with self.store.lock:
            if actor.role is Role.ADMIN:
                return list(self.store.meal_plans.values())
            if actor.role is Role.CLIENT:
                return [
                    plan
                    for plan in self.store.meal_plans.values()
                    if plan.client_id == actor.id
                ]
            if actor.role is Role.PROVIDER:
                client_ids = {
                    assignment.client_id
                    for assignment in self.store.provider_clients.values()
                    if assignment.provider_id == actor.id
                }
                return [
                    plan
                    for plan in self.store.meal_plans.values()
                    if plan.client_id in client_ids
                ]
            raise ForbiddenError("You do not have permission to access meal plans")

    def get_meal_plan(self, meal_plan_id: int, actor: User) -> MealPlan:
        with self.store.lock:
            meal_plan = self.store.meal_plans.get(meal_plan_id)
            if not meal_plan:
                raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
            require_client_read_access(self.store, actor, meal_plan.client_id)
            return meal_plan

    def create_meal_plan(
        self,
        meal_plan_create: MealPlanCreate,
        actor: User,
    ) -> MealPlan:
        with self.store.lock:
            require_client_manage_access(
                self.store,
                actor,
                meal_plan_create.client_id,
            )
            client = self.store.users.get(meal_plan_create.client_id)
            if client is None or client.role is not Role.CLIENT:
                raise NotFoundError(
                    f"Client with id {meal_plan_create.client_id} not found"
                )
            self._ensure_no_other_active_plan(
                meal_plan_create.client_id,
                is_active=meal_plan_create.is_active,
            )
            meal_plan_id = max(self.store.meal_plans.keys(), default=0) + 1
            now = datetime.now(UTC)
            meal_plan = MealPlan(
                id=meal_plan_id,
                client_id=meal_plan_create.client_id,
                start_date=meal_plan_create.start_date,
                end_date=meal_plan_create.end_date,
                is_active=meal_plan_create.is_active,
                created_at=now,
                updated_at=now,
            )
            self.store.meal_plans[meal_plan_id] = meal_plan
            return meal_plan

    def update_meal_plan(
        self,
        meal_plan_id: int,
        meal_plan_update: MealPlanUpdate,
        actor: User,
    ) -> MealPlan:
        with self.store.lock:
            meal_plan = self.store.meal_plans.get(meal_plan_id)
            if meal_plan is None:
                raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
            require_client_manage_access(self.store, actor, meal_plan.client_id)
            self._ensure_no_other_active_plan(
                meal_plan.client_id,
                is_active=meal_plan_update.is_active,
                exclude_meal_plan_id=meal_plan_id,
            )
            planned_meal_dates = [
                meal.meal_date
                for meal in self.store.planned_meals.values()
                if meal.meal_plan_id == meal_plan_id
            ]
            if any(
                not meal_plan_update.start_date
                <= meal_date
                <= meal_plan_update.end_date
                for meal_date in planned_meal_dates
            ):
                raise MealPlanDateConflictError(
                    "Updated plan dates must include all existing planned meal dates"
                )
            meal_plan.start_date = meal_plan_update.start_date
            meal_plan.end_date = meal_plan_update.end_date
            meal_plan.is_active = meal_plan_update.is_active
            meal_plan.updated_at = datetime.now(UTC)
            return meal_plan

    def delete_meal_plan(self, meal_plan_id: int, actor: User) -> None:
        with self.store.lock:
            meal_plan = self.store.meal_plans.get(meal_plan_id)
            if meal_plan is None:
                raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
            require_client_manage_access(self.store, actor, meal_plan.client_id)
            if any(
                meal.meal_plan_id == meal_plan_id
                for meal in self.store.planned_meals.values()
            ):
                raise MealPlanNotEmptyError(
                    f"Meal plan with ID {meal_plan_id} still contains planned meals"
                )
            del self.store.meal_plans[meal_plan_id]

    def _ensure_no_other_active_plan(
        self,
        client_id: int,
        *,
        is_active: bool,
        exclude_meal_plan_id: int | None = None,
    ) -> None:
        if is_active and any(
            plan.client_id == client_id
            and plan.id != exclude_meal_plan_id
            and plan.is_active
            for plan in self.store.meal_plans.values()
        ):
            raise ActiveMealPlanConflictError(
                f"Client with id {client_id} already has an active meal plan"
            )
