"""Abstract interface for provider-client assignments."""

from abc import ABC, abstractmethod

from app.models.provider_clients import ProviderClient
from app.models.user import User


class ProviderClientService(ABC):
    """Define operations for listing and creating provider-client assignments."""

    @abstractmethod
    def list_clients(self, provider_id: int, actor: User) -> list[ProviderClient]:
        """List a provider's client assignments."""
        ...

    @abstractmethod
    def assign_client(
        self,
        provider_id: int,
        client_id: int,
        actor: User,
    ) -> ProviderClient:
        """Assign a client to a provider."""
        ...
