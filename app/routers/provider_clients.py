"""HTTP endpoints for provider-client assignments."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import ADMIN_RESPONSE, AUTHENTICATED_RESPONSE, CurrentActor
from app.dependencies import get_provider_client_service
from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.provider_clients import ProviderClient
from app.routers.http_errors import (
    resource_conflict,
    resource_forbidden,
    resource_not_found,
)
from app.schemas.errors import ErrorResponse
from app.schemas.provider_clients import ProviderClientCreate, ProviderClientResponse
from app.services.provider_clients import ProviderClientService

router = APIRouter(prefix="/providers", tags=["Provider Clients"])

ProviderClientServiceDep = Annotated[
    ProviderClientService, Depends(get_provider_client_service)
]
ASSIGNMENT_RESPONSES = {
    **AUTHENTICATED_RESPONSE,
    403: {"model": ErrorResponse, "description": "Insufficient permissions."},
    404: {"model": ErrorResponse, "description": "Provider or client not found."},
}


@router.get(
    "/{provider_id}/clients",
    response_model=list[ProviderClientResponse],
    summary="List a provider's clients",
    responses=ASSIGNMENT_RESPONSES,
)
def list_provider_clients(
    provider_id: int,
    service: ProviderClientServiceDep,
    actor: CurrentActor,
) -> list[ProviderClient]:
    """List assignments for the provider or an admin."""
    try:
        return service.list_clients(provider_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None


@router.post(
    "/{provider_id}/clients",
    response_model=ProviderClientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign a client to a provider",
    responses={
        **ADMIN_RESPONSE,
        404: {"model": ErrorResponse, "description": "Provider or client not found."},
        409: {"model": ErrorResponse, "description": "The assignment already exists."},
    },
)
def assign_provider_client(
    provider_id: int,
    payload: ProviderClientCreate,
    service: ProviderClientServiceDep,
    actor: CurrentActor,
) -> ProviderClient:
    """Create an assignment; only admins may do so."""
    try:
        return service.assign_client(provider_id, payload.client_id, actor)
    except ForbiddenError:
        raise resource_forbidden() from None
    except NotFoundError:
        raise resource_not_found() from None
    except ConflictError:
        raise resource_conflict() from None
