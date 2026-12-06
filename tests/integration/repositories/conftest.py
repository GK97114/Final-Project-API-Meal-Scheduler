"""Shared fixtures for repository integration tests."""

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.models.enums import Role
from app.models.user import User


@pytest.fixture
def repository_users(
    database_session_factory: sessionmaker[Session],
) -> dict[str, int]:
    """Create role-correct users used as foreign-key owners in repository tests."""
    users = (
        User(
            email="client@repository.test",
            full_name="Repository Client",
            role=Role.CLIENT,
        ),
        User(
            email="provider@repository.test",
            full_name="Repository Provider",
            role=Role.PROVIDER,
        ),
        User(
            email="admin@repository.test",
            full_name="Repository Admin",
            role=Role.ADMIN,
        ),
        User(
            email="second-client@repository.test",
            full_name="Second Repository Client",
            role=Role.CLIENT,
        ),
        User(
            email="second-provider@repository.test",
            full_name="Second Repository Provider",
            role=Role.PROVIDER,
        ),
    )
    with database_session_factory.begin() as session:
        session.add_all(users)
        session.flush()
        return {
            "client": users[0].id,
            "provider": users[1].id,
            "admin": users[2].id,
            "second_client": users[3].id,
            "second_provider": users[4].id,
        }
