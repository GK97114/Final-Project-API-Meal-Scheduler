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
from app.schemas.users import UserCreate, UserUpdate
from .base import UserService