"""Meal-plan service interface and implementations."""

from .base import MealPlanService
from .in_memory import InMemoryMealPlanService

__all__ = ["InMemoryMealPlanService", "MealPlanService"]
