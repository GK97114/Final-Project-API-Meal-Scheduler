import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.enums import Role
from app.models.user import User
from app.repositories.users import UserRepository
from app.schemas.users import UserUpdate

pytestmark = pytest.mark.integration


def test_user_repository_crud_and_case_insensitive_email_lookup(
    database_session_factory: sessionmaker[Session],
) -> None:
    with database_session_factory.begin() as session:
        users = UserRepository(session)
        provider = users.add(
            User(
                email="provider@repository.test",
                full_name="Provider User",
                role=Role.PROVIDER,
            )
        )
        client = users.add(
            User(
                email="client@repository.test",
                full_name="Client User",
                role=Role.CLIENT,
            )
        )
        provider_id = provider.id
        client_id = client.id
        assert users.get_by_id(provider_id) is provider
        assert users.get_by_email("PROVIDER@repository.test") is provider
        assert users.get_by_id(99999) is None
        assert users.get_by_email("missing@repository.test") is None
        assert users.list_all() == [provider, client]

        updated = users.replace(
            client,
            UserUpdate(email="renamed@repository.test", full_name="Updated Client"),
        )
        assert updated.email == "renamed@repository.test"
        assert updated.full_name == "Updated Client"

        users.delete(provider)
        assert users.get_by_id(provider_id) is None
        assert users.get_by_id(client_id) is client
