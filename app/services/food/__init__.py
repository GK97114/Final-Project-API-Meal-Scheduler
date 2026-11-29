"""Food service interface and implementations."""

from .base import FoodService
from .in_memory import InMemoryFoodService

__all__ = ["FoodService", "InMemoryFoodService"]
