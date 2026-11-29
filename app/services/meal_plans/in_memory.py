"""In-memory implementation of the meal service."""

from app.exceptions import NotFoundError

from app.in_memory_store import InMemoryStore
from app.models.meal_plans import MealPlan
from app.schemas.meal_plans import MealPlanCreate, MealPlanUpdate
from .base import MealService

class InMemoryMealPlanService(MealService):

    def __init__(self, store: InMemoryStore):
        self.store = store

    def list_meal_plans(self) -> list[MealPlan]:
        return list(self.store.meal_plans.values())

    def get_meal_plan(self, meal_plan_id: int) -> MealPlan:
        meal_plan = self.store.meal_plans.get(meal_plan_id)
        if not meal_plan:
            raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
        return meal_plan

    def create_meal_plan(self, meal_plan_create: MealPlanCreate) -> MealPlan:
        meal_plan_id = max(self.store.meal_plans.keys(), default=0) + 1
        meal_plan = MealPlan(id=meal_plan_id, **meal_plan_create.dict())
        self.store.meal_plans[meal_plan_id] = meal_plan
        return meal_plan

    def update_meal_plan(self, meal_plan_id: int, meal_plan_update: MealPlanUpdate) -> MealPlan:
        meal_plan = self.get_meal_plan(meal_plan_id)
        updated_data = meal_plan_update.dict(exclude_unset=True)
        for key, value in updated_data.items():
            setattr(meal_plan, key, value)
        self.store.meal_plans[meal_plan_id] = meal_plan
        return meal_plan

    def delete_meal_plan(self, meal_plan_id: int) -> None:
        if meal_plan_id not in self.store.meal_plans:
            raise NotFoundError(f"Meal plan with ID {meal_plan_id} not found")
        del self.store.meal_plans[meal_plan_id]