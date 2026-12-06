"""Database queries and persistence operations for users."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.users import UserUpdate


class UserRepository:
    """Encapsulate SQLAlchemy operations for the user model."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[User]:
        """Return users ordered by their primary key."""
        statement = select(User).order_by(User.id)
        return list(self.session.scalars(statement).all())

    def get_by_id(self, user_id: int) -> User | None:
        """Return a user by ID, or None when no such user exists."""
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Return a user by case-insensitive email address."""
        statement = select(User).where(func.lower(User.email) == email.casefold())
        return self.session.scalar(statement)

    def add(self, user: User) -> User:
        """Stage a new user and flush to populate generated fields."""
        self.session.add(user)
        self.session.flush()
        return user

    def replace(self, user: User, user_update: UserUpdate) -> User:
        """Copy replacement fields onto an existing user."""
        for field, value in user_update.model_dump().items():
            setattr(user, field, value)
        self.session.flush()
        self.session.refresh(user)
        return user

    def delete(self, user: User) -> None:
        """Stage user deletion and flush to surface foreign-key violations."""
        self.session.delete(user)
        self.session.flush()
