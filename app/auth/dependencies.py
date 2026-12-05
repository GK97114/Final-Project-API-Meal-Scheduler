"""FastAPI authentication dependencies for the application."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.users import AuthenticatedUser, get_user_for_token
from app.config import Settings
from app.dependencies import get_settings, get_user_service
from app.exceptions import NotFoundError
from app.models.enums import Role
from app.models.user import User
from app.services.users import UserService

bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
]

# Define all responses for insufficient permissions
UNAUTHORIZED_RESPONSE = {
    "description": "Missing or invalid token",
    "headers": {
        "WWW-Authenticate": {
            "description": "Authentication scheme required by this endpoint.",
            "schema": {"type": "string"},
        }
    },
}
FORBIDDEN_RESPONSE = {"description": "Insufficient permissions for this endpoint."}
AUTHENTICATED_RESPONSE = {401: UNAUTHORIZED_RESPONSE}
ADMIN_RESPONSE = {401: UNAUTHORIZED_RESPONSE, 403: FORBIDDEN_RESPONSE}
PROVIDER_RESPONSE = {401: UNAUTHORIZED_RESPONSE, 403: FORBIDDEN_RESPONSE}


def missing_authentication() -> HTTPException:
    """Build the exception for missing or invalid authentication credentials."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


AppSettings = Annotated[Settings, Depends(get_settings)]


def get_authenticated_user(
    credentials: BearerCredentials, settings: AppSettings
) -> AuthenticatedUser:
    """Retrieve the authenticated user based on the provided credentials and application settings."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise missing_authentication()
    user = get_user_for_token(credentials.credentials, settings)
    if user is None:
        raise missing_authentication()
    return user


CurrentUser = Annotated[AuthenticatedUser, Depends(get_authenticated_user)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]


def get_current_actor(
    session_user: CurrentUser,
    user_service: UserServiceDep,
) -> User:
    """Resolve the token's configured ID to a persisted user with the matching role."""
    try:
        actor = user_service.get_user(session_user.user_id)
    except NotFoundError:
        raise missing_authentication() from None
    if actor.role.value != session_user.role.value:
        raise missing_authentication()
    return actor


CurrentActor = Annotated[User, Depends(get_current_actor)]


def require_admin_user(session_user: CurrentActor) -> User:
    """Ensure the persisted current user has admin privileges."""
    if session_user.role is not Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this endpoint.",
        )
    return session_user


AdminUser = Annotated[User, Depends(require_admin_user)]


def require_provider_user(session_user: CurrentActor) -> User:
    """Ensure the persisted current user has provider privileges."""
    if session_user.role is not Role.PROVIDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this endpoint.",
        )
    return session_user


ProviderUser = Annotated[User, Depends(require_provider_user)]
