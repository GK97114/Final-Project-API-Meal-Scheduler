"""HTTP endpoints for foods."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import AUTHENTICATED_RESPONSE, PROVIDER_RESPONSE, CurrentUser
from app.auth.users import AuthenticatedUser, UserRole
from app.dependencies import get_food_service
from app.exceptions import FoodInUseError, NotFoundError
from app.models.food import Food
from app.routers.http_errors import food_in_use, food_not_found
from app.schemas.errors import ErrorResponse
from app.schemas.food import FoodCreate, FoodResponse, FoodUpdate
from app.services.food import FoodService

router = APIRouter(prefix="/foods", tags=["Foods"])

FoodServiceDep = Annotated[FoodService, Depends(get_food_service)]


def require_provider_or_admin_user(
    current_user: CurrentUser,
) -> AuthenticatedUser:
    """Allow providers and admins to manage the shared food catalog."""
    if current_user.role not in (UserRole.PROVIDER, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this endpoint.",
        )
    return current_user


ProviderOrAdminUser = Annotated[
    AuthenticatedUser, Depends(require_provider_or_admin_user)
]


@router.get(
    "",
    response_model=list[FoodResponse],
    summary="List foods",
    description="Return foods in the shared catalog.",
    responses=AUTHENTICATED_RESPONSE,
)
def list_foods(service: FoodServiceDep, _current_user: CurrentUser) -> list[Food]:
    """Return all foods from the service layer."""
    return service.list_foods()


@router.get(
    "/{food_id}",
    response_model=FoodResponse,
    summary="Get a food",
    description="Return the food identified by the path parameter.",
    responses={
        **AUTHENTICATED_RESPONSE,
        404: {"model": ErrorResponse, "description": "Food not found."},
    },
)
def get_food(food_id: int, service: FoodServiceDep, _current_user: CurrentUser) -> Food:
    """Return a food by its ID."""
    try:
        return service.get_food(food_id)
    except NotFoundError:
        raise food_not_found() from None


@router.post(
    "",
    response_model=FoodResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a food",
    description="Add a food to the shared catalog.",
    responses=PROVIDER_RESPONSE,
)
def create_food(
    payload: FoodCreate,
    service: FoodServiceDep,
    _provider_or_admin: ProviderOrAdminUser,
) -> Food:
    """Create a food in the shared catalog."""
    return service.create_food(payload)


@router.put(
    "/{food_id}",
    response_model=FoodResponse,
    summary="Update a food",
    description="Replace the details of a food in the shared catalog.",
    responses={
        **PROVIDER_RESPONSE,
        404: {"model": ErrorResponse, "description": "Food not found."},
    },
)
def update_food(
    food_id: int,
    payload: FoodUpdate,
    service: FoodServiceDep,
    _provider_or_admin: ProviderOrAdminUser,
) -> Food:
    """Replace a food's editable fields."""
    try:
        return service.update_food(food_id, payload)
    except NotFoundError:
        raise food_not_found() from None


@router.delete(
    "/{food_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a food",
    description="Delete a food that is not used by any planned meal.",
    responses={
        **PROVIDER_RESPONSE,
        404: {"model": ErrorResponse, "description": "Food not found."},
        409: {
            "model": ErrorResponse,
            "description": "Food is referenced by a planned meal.",
        },
    },
)
def delete_food(
    food_id: int,
    service: FoodServiceDep,
    _provider_or_admin: ProviderOrAdminUser,
) -> None:
    """Delete an unused food from the shared catalog."""
    try:
        service.delete_food(food_id)
    except NotFoundError:
        raise food_not_found() from None
    except FoodInUseError:
        raise food_in_use() from None
