"""Relational database user service implementation."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import (
    ConflictError,
    DuplicateUserError,
    NotFoundError,
    UserInUseError,
)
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
