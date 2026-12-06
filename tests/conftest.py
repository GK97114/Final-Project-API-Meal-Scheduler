"""Shared fixtures for PostgreSQL repository and route integration tests."""

import os
from collections.abc import Callable, Generator

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker
from starlette.testclient import TestClient

from app import models as _models  # noqa: F401
from app.auth.users import UserRole, get_token_for_role
from app.config import Settings, StorageBackend
from app.database.session import create_database
from app.models.base import Base
from app.models.enums import Role
from app.models.user import User

TEST_TOKENS = {
    UserRole.CLIENT: "integration-client-token",
    UserRole.PROVIDER: "integration-provider-token",
    UserRole.ADMIN: "integration-admin-token",
}


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Return a URL explicitly targeting the disposable PostgreSQL test database."""
    if "TEST_DATABASE_URL" in os.environ:
        database_url = os.environ["TEST_DATABASE_URL"]
    else:
        database_url = dotenv_values(".env").get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests.")

    parsed_url = make_url(database_url)
    if (
        parsed_url.get_backend_name() != "postgresql"
        or parsed_url.database != "app_db_test"
    ):
        pytest.fail(
            "TEST_DATABASE_URL must point to the disposable PostgreSQL database "
            "named app_db_test."
        )
    return database_url


@pytest.fixture(scope="session")
def database_engine(test_database_url: str) -> Generator[Engine, None, None]:
    """Create schema from mapped metadata; this does not test Alembic migrations."""
    settings = Settings(
        _env_file=None,
        database_url=test_database_url,
        storage_backend=StorageBackend.DATABASE,
    )
    infrastructure = create_database(settings)
    engine = infrastructure.engine

    with engine.begin() as connection:
        connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS citext")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def database_session_factory(
    database_engine: Engine,
) -> Generator[sessionmaker[Session], None, None]:
    """Provide an engine-bound session factory and clear data around each test."""
    _truncate_test_tables(database_engine)
    factory = sessionmaker(
        bind=database_engine,
        autoflush=False,
        expire_on_commit=False,
    )
    try:
        yield factory
    finally:
        _truncate_test_tables(database_engine)


@pytest.fixture
def database_session(
    database_session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Provide a repository-ready SQLAlchemy session for one test."""
    session = database_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def integration_settings(test_database_url: str) -> Settings:
    """Provide isolated settings used by the database-backed API fixture."""
    return Settings(
        _env_file=None,
        database_url=test_database_url,
        storage_backend=StorageBackend.DATABASE,
        CLIENT_TEST_TOKEN=TEST_TOKENS[UserRole.CLIENT],
        PROVIDER_TEST_TOKEN=TEST_TOKENS[UserRole.PROVIDER],
        ADMIN_TEST_TOKEN=TEST_TOKENS[UserRole.ADMIN],
        CLIENT_TEST_USER_ID=1,
        PROVIDER_TEST_USER_ID=2,
        ADMIN_TEST_USER_ID=3,
    )


@pytest.fixture
def database_test_users(
    database_session_factory: sessionmaker[Session],
    integration_settings: Settings,
) -> dict[UserRole, User]:
    """Seed client, provider, and admin actors for authenticated route tests."""
    role_users = (
        (UserRole.CLIENT, Role.CLIENT, "client@example.test", "Test Client"),
        (UserRole.PROVIDER, Role.PROVIDER, "provider@example.test", "Test Provider"),
        (UserRole.ADMIN, Role.ADMIN, "admin@example.test", "Test Admin"),
    )
    expected_ids = {
        UserRole.CLIENT: integration_settings.default_user_id,
        UserRole.PROVIDER: integration_settings.default_provider_id,
        UserRole.ADMIN: integration_settings.default_admin_id,
    }
    users: dict[UserRole, User] = {}

    with database_session_factory.begin() as session:
        for token_role, model_role, email, full_name in role_users:
            user = User(email=email, full_name=full_name, role=model_role)
            session.add(user)
            session.flush()
            if user.id != expected_ids[token_role]:
                raise AssertionError(
                    "Test user IDs must match the configured static-token IDs."
                )
            users[token_role] = user

    return users


@pytest.fixture
def auth_headers(
    integration_settings: Settings,
) -> Callable[[UserRole], dict[str, str]]:
    """Build an Authorization header for one configured test actor."""

    def build_headers(role: UserRole) -> dict[str, str]:
        token = get_token_for_role(role, integration_settings)
        return {"Authorization": f"Bearer {token}"}

    return build_headers


@pytest.fixture
def database_client(
    database_test_users: dict[UserRole, User],
    integration_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    """Run the FastAPI app against the disposable PostgreSQL test database."""
    monkeypatch.setenv("STORAGE_BACKEND", integration_settings.storage_backend.value)
    monkeypatch.setenv("DATABASE_URL", integration_settings.database_url or "")
    monkeypatch.setenv(
        "CLIENT_TEST_TOKEN",
        integration_settings.default_user_token,
    )
    monkeypatch.setenv(
        "PROVIDER_TEST_TOKEN",
        integration_settings.default_provider_token,
    )
    monkeypatch.setenv(
        "ADMIN_TEST_TOKEN",
        integration_settings.default_admin_token,
    )
    monkeypatch.setenv(
        "CLIENT_TEST_USER_ID",
        str(integration_settings.default_user_id),
    )
    monkeypatch.setenv(
        "PROVIDER_TEST_USER_ID",
        str(integration_settings.default_provider_id),
    )
    monkeypatch.setenv(
        "ADMIN_TEST_USER_ID",
        str(integration_settings.default_admin_id),
    )

    from app.main import app

    with TestClient(app) as client:
        yield client


def _truncate_test_tables(engine: Engine) -> None:
    """Clear mapped application tables and reset identity sequences."""
    table_names = ", ".join(
        engine.dialect.identifier_preparer.quote(table.name)
        for table in Base.metadata.sorted_tables
    )
    if not table_names:
        return
    with engine.begin() as connection:
        connection.exec_driver_sql(
            f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"
        )
