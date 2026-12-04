"""Database queries and persistence operations for provider-client assignments."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.provider_clients import ProviderClient


class ProviderClientRepository:
    """Encapsulate SQLAlchemy operations for provider-client assignments."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_all(self) -> list[ProviderClient]:
        """Return assignments ordered by their primary key."""
        statement = select(ProviderClient).order_by(ProviderClient.id)
        return list(self.session.scalars(statement).all())

    def list_by_provider_id(self, provider_id: int) -> list[ProviderClient]:
        """Return a provider's assignments ordered by client ID."""
        statement = (
            select(ProviderClient)
            .where(ProviderClient.provider_id == provider_id)
            .order_by(ProviderClient.client_id)
        )
        return list(self.session.scalars(statement).all())

    def list_by_client_id(self, client_id: int) -> list[ProviderClient]:
        """Return a client's provider assignments ordered by provider ID."""
        statement = (
            select(ProviderClient)
            .where(ProviderClient.client_id == client_id)
            .order_by(ProviderClient.provider_id)
        )
        return list(self.session.scalars(statement).all())

    def get_by_pair(
        self,
        provider_id: int,
        client_id: int,
    ) -> ProviderClient | None:
        """Return an assignment for a provider/client pair, if present."""
        statement = select(ProviderClient).where(
            ProviderClient.provider_id == provider_id,
            ProviderClient.client_id == client_id,
        )
        return self.session.scalar(statement)

    def add(self, assignment: ProviderClient) -> ProviderClient:
        """Stage an assignment and flush generated fields."""
        self.session.add(assignment)
        self.session.flush()
        return assignment

    def delete(self, assignment: ProviderClient) -> None:
        """Stage assignment deletion and flush."""
        self.session.delete(assignment)
        self.session.flush()
