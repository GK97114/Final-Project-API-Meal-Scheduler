"""In-memory tests for the provider-client service, ensuring proper handling of assignments, scoping, and permission checks."""

from datetime import UTC, datetime

import pytest

from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.user import User
from app.services.provider_clients import InMemoryProviderClientService


def add_user(store: InMemoryStore, user_id: int, role: Role) -> User:
    now = datetime.now(UTC)
    user = User(
        id=user_id,
        email=f"{role.value}{user_id}@example.com",
        full_name=f"Test {role.value}",
        role=role,
        created_at=now,
        updated_at=now,
    )
    store.users[user_id] = user
    return user


def test_assignments_are_admin_created_and_provider_scoped() -> None:
    store = InMemoryStore()
    provider = add_user(store, 1, Role.PROVIDER)
    client = add_user(store, 2, Role.CLIENT)
    other_provider = add_user(store, 3, Role.PROVIDER)
    admin = add_user(store, 4, Role.ADMIN)
    service = InMemoryProviderClientService(store)

    assignment = service.assign_client(provider.id, client.id, admin)

    assert service.list_clients(provider.id, provider) == [assignment]
    with pytest.raises(ConflictError):
        service.assign_client(provider.id, client.id, admin)
    with pytest.raises(ForbiddenError):
        service.assign_client(provider.id, client.id, provider)
    with pytest.raises(ForbiddenError):
        service.list_clients(provider.id, client)
    with pytest.raises(NotFoundError):
        service.list_clients(provider.id, other_provider)
    with pytest.raises(NotFoundError):
        service.assign_client(999, client.id, admin)
    with pytest.raises(NotFoundError):
        service.assign_client(provider.id, 999, admin)
