"""Defined permissions for user roles and access for authentication and authorization."""

from dataclasses import dataclass
from enum import Enum

from app.config import Settings


class UserRole(str, Enum):
    """Enumeration of user roles available in the application."""

    ADMIN = "admin"
    PROVIDER = "provider"  # A user that manages user's meal plans
    USER = "user"


@dataclass(frozen=True)
class AuthenticatedUser:
    """Represents an authenticated user with a specific role."""

    username: str
    role: UserRole


def get_user_for_token(token: str, settings: Settings) -> AuthenticatedUser:
    """Return the authenticated user associated with the given token."""
    user_token = get_token_for_role(UserRole.USER, settings)
    provider_token = get_token_for_role(UserRole.PROVIDER, settings)
    admin_token = get_token_for_role(UserRole.ADMIN, settings)

    # Check if enviroment values are not empty and match the provided token
    if token == user_token and user_token:
        return AuthenticatedUser(username="user", role=UserRole.USER)
    if token == provider_token and provider_token:
        return AuthenticatedUser(username="provider", role=UserRole.PROVIDER)
    if token == admin_token and admin_token:
        return AuthenticatedUser(username="admin", role=UserRole.ADMIN)
    raise ValueError("Invalid token or token not associated with any user role.")


def get_token_for_role(role: UserRole, settings: Settings) -> str:
    """Return a token associated with the given role."""
    if role is UserRole.USER:
        return settings.default_user_token
    if role is UserRole.PROVIDER:
        return settings.default_provider_token
    if role is UserRole.ADMIN:
        return settings.default_admin_token
    raise ValueError(f"No token available for role: {role}")
