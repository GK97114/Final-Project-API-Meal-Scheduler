"""Food service interface and implementation."""

from .base import FoodService
from .in_memory import InMemoryFoodService
# TODO Import the database service here

__all__ = ["FoodService", "InMemoryFoodService"]  # TODO add the database service here when implemented