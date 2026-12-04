"""HTTP endpoints for meal plans."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import ADMIN_RESPONSE, AdminUser
from app.dependencies import get_meal_plan_service
from app.exceptions import ConflictError, NotFoundError
from app.models.meal_plans import MealPlan
from app.routers.http_errors import (
    client_not_found,
    meal_plan_conflict,
    meal_plan_not_found,
)
from app.schemas.errors import ErrorResponse
from app.schemas.meal_plans import MealPlanCreate, MealPlanResponse, MealPlanUpdate
from app.services.meal_plans import MealPlanService

router = APIRouter(prefix="/meal-plans", tags=["Meal Plans"])

MealPlanServiceDep = Annotated[MealPlanService, Depends(get_meal_plan_service)]


@router.get(
    "",
    response_model=list[MealPlanResponse],
    summary="List meal plans",
    description="Return all meal plans. This route is temporarily admin-only until "
    "actor-aware ownership and assignment checks are available.",
    responses=ADMIN_RESPONSE,
)
def list_meal_plans(
    service: MealPlanServiceDep, _admin_user: AdminUser
) -> list[MealPlan]:
    """Return all meal plans for an administrator."""
    return service.list_meal_plans()


@router.get(
    "/{meal_plan_id}",
    response_model=MealPlanResponse,
    summary="Get a meal plan",
    description="Return one meal plan. This route is temporarily admin-only until "
    "actor-aware ownership and assignment checks are available.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "Meal plan not found."},
    },
)
def get_meal_plan(
    meal_plan_id: int, service: MealPlanServiceDep, _admin_user: AdminUser
) -> MealPlan:
    """Return a meal plan by its ID."""
    try:
        return service.get_meal_plan(meal_plan_id)
    except NotFoundError:
        raise meal_plan_not_found() from None


@router.post(
    "",
    response_model=MealPlanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a meal plan",
    description="Create a meal plan for a client. This route is temporarily "
    "admin-only until actor-aware ownership and assignment checks are available.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "Client or meal plan not found."},
        409: {
            "model": ErrorResponse,
            "description": "The client already has another active plan.",
        },
    },
)
def create_meal_plan(
    payload: MealPlanCreate,
    service: MealPlanServiceDep,
    _admin_user: AdminUser,
) -> MealPlan:
    """Create a meal plan."""
    try:
        return service.create_meal_plan(payload)
    except NotFoundError:
        raise client_not_found() from None
    except ConflictError:
        raise meal_plan_conflict() from None


@router.put(
    "/{meal_plan_id}",
    response_model=MealPlanResponse,
    summary="Update a meal plan",
    description="Replace the plan dates and active state. This route is temporarily "
    "admin-only until actor-aware ownership and assignment checks are available.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "Meal plan not found."},
        409: {
            "model": ErrorResponse,
            "description": "The update conflicts with active plans or scheduled meals.",
        },
    },
)
def update_meal_plan(
    meal_plan_id: int,
    payload: MealPlanUpdate,
    service: MealPlanServiceDep,
    _admin_user: AdminUser,
) -> MealPlan:
    """Replace a meal plan's dates and active state."""
    try:
        return service.update_meal_plan(meal_plan_id, payload)
    except NotFoundError:
        raise meal_plan_not_found() from None
    except ConflictError:
        raise meal_plan_conflict() from None


@router.delete(
    "/{meal_plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a meal plan",
    description="Delete an empty meal plan. This route is temporarily admin-only "
    "until actor-aware ownership and assignment checks are available.",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "Meal plan not found."},
        409: {
            "model": ErrorResponse,
            "description": "Meal plan still contains scheduled meals.",
        },
    },
)
def delete_meal_plan(
    meal_plan_id: int, service: MealPlanServiceDep, _admin_user: AdminUser
) -> None:
    """Delete an empty meal plan."""
    try:
        service.delete_meal_plan(meal_plan_id)
    except NotFoundError:
        raise meal_plan_not_found() from None
    except ConflictError:
        raise meal_plan_conflict() from None
