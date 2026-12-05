"""Defined permissions for user roles and access for authentication and authorization."""

from dataclasses import dataclass
from enum import Enum

from app.config import Settings


class UserRole(str, Enum):
    """Enumeration of user roles available in the application."""

    ADMIN = "admin"
    PROVIDER = "provider"  # A user that manages user's meal plans
    CLIENT = "client"


@dataclass(frozen=True)
class AuthenticatedUser:
    """Represents an authenticated user with a specific role."""

    username: str
    role: UserRole
    user_id: int


def get_user_for_token(
    token: str,
    settings: Settings,
) -> AuthenticatedUser | None:
    """Return the authenticated user associated with the given token."""
    for role in (UserRole.CLIENT, UserRole.PROVIDER, UserRole.ADMIN):
        configured_token = get_token_for_role(role, settings)
        if token and configured_token and token == configured_token:
            return AuthenticatedUser(
                username=role.value,
                role=role,
                user_id=get_user_id_for_role(role, settings),
            )
    return None


def get_token_for_role(role: UserRole, settings: Settings) -> str:
    """Return a token associated with the given role."""
    if role is UserRole.CLIENT:
        return settings.default_user_token
    if role is UserRole.PROVIDER:
        return settings.default_provider_token
    if role is UserRole.ADMIN:
        return settings.default_admin_token
    raise ValueError(f"No token available for role: {role}")


def get_user_id_for_role(role: UserRole, settings: Settings) -> int:
    """Return the configured persisted-user ID associated with a token role."""
    if role is UserRole.CLIENT:
        return settings.default_user_id
    if role is UserRole.PROVIDER:
        return settings.default_provider_id
    if role is UserRole.ADMIN:
        return settings.default_admin_id
    raise ValueError(f"No user ID available for role: {role}")
