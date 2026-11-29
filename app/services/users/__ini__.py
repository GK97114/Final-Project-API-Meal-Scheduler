"""User service interface and implementation."""

from .base import UserService
from .in_memory import InMemoryUserService
# TODO import the database service here

__all__ = ["UserService", "InMemoryUserService"]  # TODO add the database service here when implemented