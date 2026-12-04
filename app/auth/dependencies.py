"""FastAPI authentication dependencies for the application."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings
from app.dependencies import get_settings
from app.auth.users import AuthenticatedUser, UserRole, get_user_for_token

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

def require_admin_user(session_user: CurrentUser) -> AuthenticatedUser:
    """Ensure the current user has admin privileges."""
    if session_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this endpoint.",
        )
    return session_user

AdminUser = Annotated[AuthenticatedUser, Depends(require_admin_user)]

def require_provider_user(session_user: CurrentUser) -> AuthenticatedUser:
    """Ensure the current user has provider privileges."""
    if session_user.role != UserRole.PROVIDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this endpoint.",
        )
    return session_user

ProviderUser = Annotated[AuthenticatedUser, Depends(require_provider_user)]
