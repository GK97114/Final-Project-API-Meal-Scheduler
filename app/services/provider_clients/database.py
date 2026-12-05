"""Database implementation of provider-client assignments."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.enums import Role
from app.models.provider_clients import ProviderClient
from app.models.user import User
from app.repositories.provider_clients import ProviderClientRepository
from app.repositories.users import UserRepository

from .base import ProviderClientService


class DatabaseProviderClientService(ProviderClientService):
    """Manage provider-client assignments using SQLAlchemy persistence."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_clients(self, provider_id: int, actor: User) -> list[ProviderClient]:
        with self._session_factory() as session:
            self._get_provider(UserRepository(session), provider_id)
            if actor.role is Role.PROVIDER and actor.id != provider_id:
                raise NotFoundError(f"Provider with id {provider_id} not found")
            if actor.role not in (Role.ADMIN, Role.PROVIDER):
                raise ForbiddenError("Only providers and admins may view assignments")
            return ProviderClientRepository(session).list_by_provider_id(provider_id)

    def assign_client(
        self,
        provider_id: int,
        client_id: int,
        actor: User,
    ) -> ProviderClient:
        if actor.role is not Role.ADMIN:
            raise ForbiddenError("Only admins may assign clients to providers")
        try:
            with self._session_factory.begin() as session:
                users = UserRepository(session)
                provider = self._get_provider(users, provider_id)
                client = users.get_by_id(client_id)
                if client is None or client.role is not Role.CLIENT:
                    raise NotFoundError(f"Client with id {client_id} not found")
                assignments = ProviderClientRepository(session)
                if assignments.get_by_pair(provider.id, client.id) is not None:
                    raise ConflictError(
                        f"Client {client_id} is already assigned to provider {provider_id}"
                    )
                return assignments.add(
                    ProviderClient(provider_id=provider.id, client_id=client.id)
                )
        except IntegrityError:
            raise ConflictError(
                f"Client {client_id} is already assigned to provider {provider_id}"
            ) from None

    @staticmethod
    def _get_provider(users: UserRepository, provider_id: int) -> User:
        provider = users.get_by_id(provider_id)
        if provider is None or provider.role is not Role.PROVIDER:
            raise NotFoundError(f"Provider with id {provider_id} not found")
        return provider
