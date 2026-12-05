"""Nutrition-goal service interface and implementations."""

from .base import GoalService
from .database import DatabaseGoalService
from .in_memory import InMemoryGoalService

__all__ = ["DatabaseGoalService", "GoalService", "InMemoryGoalService"]
