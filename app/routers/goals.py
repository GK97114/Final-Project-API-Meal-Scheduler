"""HTTP endpoints for client nutrition goals."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.dependencies import AUTHENTICATED_RESPONSE, CurrentActor
from app.dependencies import get_goal_service
from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.nutrition_goals import NutritionGoal
from app.routers.http_errors import (
    resource_conflict,
    resource_forbidden,
    resource_not_found,
)
from app.schemas.errors import ErrorResponse
from app.schemas.nutrition_goals import NutritionGoalResponse, NutritionGoalUpdate
from app.services.goals import GoalService

router = APIRouter(prefix="/clients", tags=["Goals"])

GoalServiceDep = Annotated[GoalService, Depends(get_goal_service)]
GOAL_RESPONSES = {
    **AUTHENTICATED_RESPONSE,
    403: {"model": ErrorResponse, "description": "Insufficient permissions."},
    404: {"model": ErrorResponse, "description": "Client or nutrition goal not found."},
}


@router.get(
    "/{client_id}/goals",
    response_model=NutritionGoalResponse,
    summary="Get a client's nutrition goal",
    description="Return a client's goal to that client, an assigned provider, or an admin.",
    responses=GOAL_RESPONSES,
)
def get_goal(
    client_id: int,
    service: GoalServiceDep,
    actor: CurrentActor,
) -> NutritionGoal:
    """Return a client's nutrition goal."""
    try:
        return service.get_goal(client_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None


@router.put(
    "/{client_id}/goals",
    response_model=NutritionGoalResponse,
    summary="Set a client's nutrition goal",
    description="Create or replace a goal for an assigned client; admins may manage any client.",
    responses={
        **GOAL_RESPONSES,
        409: {
            "model": ErrorResponse,
            "description": "The goal conflicts with stored data.",
        },
    },
)
def set_goal(
    client_id: int,
    payload: NutritionGoalUpdate,
    service: GoalServiceDep,
    actor: CurrentActor,
) -> NutritionGoal:
    """Create or replace a client's nutrition goal."""
    try:
        return service.set_goal(client_id, payload, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None
