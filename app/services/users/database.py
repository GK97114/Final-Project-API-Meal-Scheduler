"""Relational database user service implementation."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import (
    ConflictError,
    DuplicateUserError,
    NotFoundError,
    UserInUseError,
)
from app.models.enums import Role
from app.models.user import User
from app.repositories.users import UserRepository
from app.schemas.users import UserCreate, UserUpdate

from .base import UserService


def _ensure_unique(
    users: UserRepository,
    email: str,
    *,
    exclude_user_id: int | None = None,
) -> None:
    """Raise when another user already has the email address."""
    existing_user = users.get_by_email(email)
    if existing_user is not None and existing_user.id != exclude_user_id:
        raise DuplicateUserError(f"User with email {email} already exists")


class DatabaseUserService(UserService):
    """Relational database implementation of the UserService."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def list_users(self) -> list[User]:
        with self._session_factory() as session:
            return UserRepository(session).list_all()

    def get_user(self, user_id: int) -> User:
        with self._session_factory() as session:
            user = UserRepository(session).get_by_id(user_id)
            if user is None:
                raise NotFoundError(f"User with ID {user_id} not found")
            return user

    def create_user(self, user_create: UserCreate) -> User:
        try:
            with self._session_factory.begin() as session:
                users = UserRepository(session)
                _ensure_unique(users, user_create.email)
                user = User(
                    email=str(user_create.email),
                    full_name=user_create.full_name,
                    role=Role.CLIENT,
                )
                users.add(user)
                return user
        except IntegrityError:
            raise ConflictError("A user with this email already exists") from None

    def update_user(self, user_id: int, user_update: UserUpdate) -> User:
        try:
            with self._session_factory.begin() as session:
                users = UserRepository(session)
                user = users.get_by_id(user_id)
                if user is None:
                    raise NotFoundError(f"User with ID {user_id} was not found.")
                _ensure_unique(users, user_update.email, exclude_user_id=user_id)
                updated = users.replace(user, user_update)
                session.refresh(updated)
                return updated
        except IntegrityError:
            raise ConflictError("A user with this email already exists") from None

    def delete_user(self, user_id: int) -> None:
        try:
            with self._session_factory.begin() as session:
                users = UserRepository(session)
                user = users.get_by_id(user_id)
                if user is None:
                    raise NotFoundError(f"User with ID {user_id} was not found.")
                users.delete(user)
        except IntegrityError:
            raise UserInUseError(
                f"User with ID {user_id} is in use and cannot be deleted"
            ) from None
