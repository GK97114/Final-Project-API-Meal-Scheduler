"""Shared access checks for service-layer resource ownership."""

from app.exceptions import ClientNotAssignedError, ForbiddenError, NotFoundError
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.user import User


def require_client_read_access(
    store: InMemoryStore,
    actor: User,
    client_id: int,
) -> None:
    """Allow clients to read their own data and providers their assigned clients'."""
    if actor.role is Role.ADMIN:
        return
    if actor.role is Role.CLIENT:
        if actor.id != client_id:
            raise NotFoundError(f"Client with id {client_id} not found")
        return
    if actor.role is Role.PROVIDER:
        if _is_assigned_provider(store, actor.id, client_id):
            return
        raise ClientNotAssignedError(
            f"Client with id {client_id} is not assigned to provider {actor.id}"
        )
    raise ForbiddenError("You do not have permission to access client resources")


def require_client_manage_access(
    store: InMemoryStore,
    actor: User,
    client_id: int,
) -> None:
    """Allow admins and assigned providers to manage a client's planning data."""
    if actor.role is Role.ADMIN:
        return
    if actor.role is Role.PROVIDER:
        if _is_assigned_provider(store, actor.id, client_id):
            return
        raise ClientNotAssignedError(
            f"Client with id {client_id} is not assigned to provider {actor.id}"
        )
    raise ForbiddenError("You do not have permission to manage client resources")


def _is_assigned_provider(
    store: InMemoryStore,
    provider_id: int,
    client_id: int,
) -> bool:
    return any(
        assignment.provider_id == provider_id and assignment.client_id == client_id
        for assignment in store.provider_clients.values()
    )
