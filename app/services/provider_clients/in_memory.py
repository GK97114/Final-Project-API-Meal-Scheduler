"""In-memory implementation of provider-client assignments."""

from datetime import UTC, datetime

from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.provider_clients import ProviderClient
from app.models.user import User

from .base import ProviderClientService


class InMemoryProviderClientService(ProviderClientService):
    """Manage provider-client assignments in the shared in-memory store."""

    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def list_clients(self, provider_id: int, actor: User) -> list[ProviderClient]:
        with self.store.lock:
            provider = self._get_provider(provider_id)
            if actor.role is Role.PROVIDER and actor.id != provider.id:
                raise NotFoundError(f"Provider with id {provider_id} not found")
            if actor.role not in (Role.ADMIN, Role.PROVIDER):
                raise ForbiddenError("Only providers and admins may view assignments")
            return sorted(
                (
                    assignment
                    for assignment in self.store.provider_clients.values()
                    if assignment.provider_id == provider_id
                ),
                key=lambda assignment: assignment.client_id,
            )

    def assign_client(
        self,
        provider_id: int,
        client_id: int,
        actor: User,
    ) -> ProviderClient:
        if actor.role is not Role.ADMIN:
            raise ForbiddenError("Only admins may assign clients to providers")
        with self.store.lock:
            provider = self._get_provider(provider_id)
            client = self.store.users.get(client_id)
            if client is None or client.role is not Role.CLIENT:
                raise NotFoundError(f"Client with id {client_id} not found")
            if any(
                assignment.provider_id == provider.id
                and assignment.client_id == client.id
                for assignment in self.store.provider_clients.values()
            ):
                raise ConflictError(
                    f"Client {client_id} is already assigned to provider {provider_id}"
                )
            assignment_id = max(self.store.provider_clients, default=0) + 1
            now = datetime.now(UTC)
            assignment = ProviderClient(
                id=assignment_id,
                provider_id=provider.id,
                client_id=client.id,
                created_at=now,
                updated_at=now,
            )
            self.store.provider_clients[assignment_id] = assignment
            return assignment

    def _get_provider(self, provider_id: int) -> User:
        provider = self.store.users.get(provider_id)
        if provider is None or provider.role is not Role.PROVIDER:
            raise NotFoundError(f"Provider with id {provider_id} not found")
        return provider
