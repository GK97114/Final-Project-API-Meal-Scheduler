import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.provider_clients import ProviderClient
from app.repositories.provider_clients import ProviderClientRepository

pytestmark = pytest.mark.integration


def test_provider_client_repository_lists_and_gets_assignments(
    database_session_factory: sessionmaker[Session],
    repository_users: dict[str, int],
) -> None:
    client_id = repository_users["client"]
    provider_id = repository_users["provider"]
    second_client_id = repository_users["second_client"]
    second_provider_id = repository_users["second_provider"]
    with database_session_factory.begin() as session:
        assignments = ProviderClientRepository(session)
        first = assignments.add(
            ProviderClient(provider_id=provider_id, client_id=client_id)
        )
        second = assignments.add(
            ProviderClient(provider_id=second_provider_id, client_id=client_id)
        )
        third = assignments.add(
            ProviderClient(provider_id=provider_id, client_id=second_client_id)
        )

        assert assignments.list_all() == [first, second, third]
        assert assignments.list_by_provider_id(provider_id) == [first, third]
        assert assignments.list_by_client_id(client_id) == [first, second]
        assert assignments.get_by_pair(provider_id, client_id) is first
        assert assignments.get_by_pair(second_provider_id, second_client_id) is None

        assignments.delete(second)
        assert assignments.get_by_pair(second_provider_id, client_id) is None
