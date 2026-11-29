"""Nutrition-goal service interface and implementations."""

from .base import GoalService
from .in_memory import InMemoryGoalService

__all__ = ["GoalService", "InMemoryGoalService"]
