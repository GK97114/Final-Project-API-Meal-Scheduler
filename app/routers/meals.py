"""HTTP endpoints for planned meals and their food items."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import AUTHENTICATED_RESPONSE, CurrentActor
from app.dependencies import get_planned_meal_service
from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.planned_meal_items import PlannedMealItem
from app.models.planned_meals import PlannedMeal
from app.routers.http_errors import (
    resource_conflict,
    resource_forbidden,
    resource_not_found,
)
from app.schemas.errors import ErrorResponse
from app.schemas.planned_meal_items import (
    PlannedMealItemCreate,
    PlannedMealItemResponse,
    PlannedMealItemUpdate,
)
from app.schemas.planned_meals import PlannedMealCreate, PlannedMealResponse
from app.services.meals import PlannedMealService

router = APIRouter(tags=["Meals"])

PlannedMealServiceDep = Annotated[PlannedMealService, Depends(get_planned_meal_service)]
MEAL_RESPONSES = {
    **AUTHENTICATED_RESPONSE,
    403: {"model": ErrorResponse, "description": "Insufficient permissions."},
    404: {
        "model": ErrorResponse,
        "description": "Meal, plan, or related resource not found.",
    },
}
MEAL_CONFLICT_RESPONSES = {
    **MEAL_RESPONSES,
    409: {
        "model": ErrorResponse,
        "description": "The requested meal change conflicts with its state.",
    },
}


@router.get(
    "/meals",
    response_model=list[PlannedMealResponse],
    summary="List visible planned meals",
    responses=MEAL_RESPONSES,
)
def list_meals(
    service: PlannedMealServiceDep,
    actor: CurrentActor,
    meal_plan_id: int | None = None,
) -> list[PlannedMeal]:
    """List meals visible to the current actor."""
    try:
        return service.list_meals(actor, meal_plan_id)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None


@router.get(
    "/meals/{meal_id}",
    response_model=PlannedMealResponse,
    summary="Get a planned meal",
    responses=MEAL_RESPONSES,
)
def get_meal(
    meal_id: int,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMeal:
    """Return a meal visible to the current actor."""
    try:
        return service.get_meal(meal_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None


@router.post(
    "/meal-plans/{meal_plan_id}/meals",
    response_model=PlannedMealResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a planned meal",
    responses=MEAL_CONFLICT_RESPONSES,
)
def create_meal(
    meal_plan_id: int,
    payload: PlannedMealCreate,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMeal:
    """Add a meal to a plan the actor is allowed to manage."""
    try:
        return service.create_meal(meal_plan_id, payload, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.patch(
    "/meals/{meal_id}/eaten",
    response_model=PlannedMealResponse,
    summary="Mark a meal as eaten",
    responses=MEAL_CONFLICT_RESPONSES,
)
def mark_meal_eaten(
    meal_id: int,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMeal:
    """Mark the current actor's meal as eaten."""
    try:
        return service.mark_eaten(meal_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.patch(
    "/meals/{meal_id}/skipped",
    response_model=PlannedMealResponse,
    summary="Mark a meal as skipped",
    responses=MEAL_CONFLICT_RESPONSES,
)
def mark_meal_skipped(
    meal_id: int,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMeal:
    """Mark the current actor's meal as skipped."""
    try:
        return service.mark_skipped(meal_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.delete(
    "/meals/{meal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a planned meal",
    responses=MEAL_CONFLICT_RESPONSES,
)
def delete_meal(
    meal_id: int,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> None:
    """Delete a planned meal and its items."""
    try:
        service.delete_meal(meal_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.post(
    "/meals/{meal_id}/items",
    response_model=PlannedMealItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a food item to a meal",
    responses=MEAL_CONFLICT_RESPONSES,
)
def add_meal_item(
    meal_id: int,
    payload: PlannedMealItemCreate,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMealItem:
    """Add an item to a planned meal."""
    try:
        return service.add_item(meal_id, payload, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.put(
    "/meals/{meal_id}/items/{item_id}",
    response_model=PlannedMealItemResponse,
    summary="Update a meal item",
    responses=MEAL_CONFLICT_RESPONSES,
)
def update_meal_item(
    meal_id: int,
    item_id: int,
    payload: PlannedMealItemUpdate,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> PlannedMealItem:
    """Replace the food and servings for a planned meal item."""
    try:
        return service.update_item(meal_id, item_id, payload, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None


@router.delete(
    "/meals/{meal_id}/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a meal item",
    responses=MEAL_CONFLICT_RESPONSES,
)
def delete_meal_item(
    meal_id: int,
    item_id: int,
    service: PlannedMealServiceDep,
    actor: CurrentActor,
) -> None:
    """Remove an item from a planned meal."""
    try:
        service.delete_item(meal_id, item_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None
