"""HTTP endpoints for users."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import (
    ADMIN_RESPONSE,
    AUTHENTICATED_RESPONSE,
    AdminUser,
    CurrentActor,
)
from app.dependencies import get_user_service
from app.exceptions import ConflictError, NotFoundError, UserInUseError
from app.models.enums import Role
from app.models.user import User
from app.routers.http_errors import duplicate_user, user_in_use, user_not_found
from app.schemas.errors import ErrorResponse
from app.schemas.users import UserCreate, UserResponse, UserUpdate
from app.services.users import UserService

router = APIRouter(prefix="/users", tags=["Users"])

UserServiceDep = Annotated[UserService, Depends(get_user_service)]


@router.get(
    "",
    response_model=list[UserResponse],
    summary="List users",
    description="Return every user to an administrator.",
    responses=ADMIN_RESPONSE,
)
def list_users(service: UserServiceDep, _admin_user: AdminUser) -> list[User]:
    """Return every user to an administrator."""
    return service.list_users()


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get one user by their ID",
    description="Return the member identified by the path parameter.",
    responses={
        **AUTHENTICATED_RESPONSE,
        404: {"model": ErrorResponse, "description": "User not found."},
    },
)
def get_user(user_id: int, service: UserServiceDep, actor: CurrentActor) -> User:
    """Return a user's own record or any record to an administrator."""
    if actor.role is not Role.ADMIN and actor.id != user_id:
        raise user_not_found()
    try:
        return service.get_user(user_id)
    except NotFoundError:
        raise user_not_found() from None


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
    description="Create a new user in the system.",
    responses={
        **ADMIN_RESPONSE,
        409: {"model": ErrorResponse, "description": "User already exists."},
    },
)
def create_user(
    payload: UserCreate, service: UserServiceDep, _admin_user: AdminUser
) -> User:
    """Create a new user in the system."""
    try:
        return service.create_user(payload)
    except ConflictError:
        raise duplicate_user() from None


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update an existing user",
    description="Update the details of an existing user identified by the path parameter.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "User not found."},
        409: {"model": ErrorResponse, "description": "User already exists."},
    },
)
def update_user(
    user_id: int, payload: UserUpdate, service: UserServiceDep, _admin_user: AdminUser
) -> User:
    """Update the details of an existing user."""
    try:
        return service.update_user(user_id, payload)
    except NotFoundError:
        raise user_not_found() from None
    except ConflictError:
        raise duplicate_user() from None


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an existing user",
    description="Delete the user identified by the path parameter.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "User not found."},
        409: {
            "model": ErrorResponse,
            "description": "User is referenced by other resources and cannot be deleted.",
        },
    },
)
def delete_user(user_id: int, service: UserServiceDep, _admin_user: AdminUser) -> None:
    """Delete the user identified by the path parameter."""
    try:
        service.delete_user(user_id)
    except NotFoundError:
        raise user_not_found() from None
    except UserInUseError:
        raise user_in_use() from None
