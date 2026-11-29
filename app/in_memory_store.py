"""Shared in-memory store for the application."""

from dataclasses import dataclass, field
from threading import RLock

from app.models.food import Food
from app.models.meal_plans import MealPlan
from app.models.nutrition_goals import NutritionGoal
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.models.provider_clients import ProviderClient
from app.models.user import User


@dataclass
class InMemoryStore:
    """Hold each models for one application instance."""

    foods: dict[int, Food] = field(default_factory=dict)
    meal_plans: dict[int, MealPlan] = field(default_factory=dict)
    nutrition_goals: dict[int, NutritionGoal] = field(default_factory=dict)
    planned_meal_items: dict[int, PlannedMealItem] = field(default_factory=dict)
    planned_meals: dict[int, PlannedMeal] = field(default_factory=dict)
    provider_clients: dict[int, ProviderClient] = field(default_factory=dict)
    users: dict[int, User] = field(default_factory=dict)
    # Lock to ensure thread-safe access to the in-memory store.
    lock: RLock = field(default_factory=RLock)
