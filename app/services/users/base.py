"""Abstract base class for the user service."""

from abc import ABC, abstractmethod

from app.models.user import User
from app.schemas.users import UserCreate, UserUpdate


class UserService(ABC):
    """Define the operations for the user service."""

    @abstractmethod
    def list_users(self) -> list[User]:
        """List users."""
        ...

    @abstractmethod
    def create_user(self, user_create: UserCreate) -> User:
        """Create a new user."""
        ...

    @abstractmethod
    def get_user(self, user_id: int) -> User:
        """Retrieve a user by their ID."""
        ...

    @abstractmethod
    def update_user(self, user_id: int, user_update: UserUpdate) -> User:
        """Update an existing user's information."""
        ...

    @abstractmethod
    def delete_user(self, user_id: int) -> None:
        """Delete a user by their ID."""
        ...
