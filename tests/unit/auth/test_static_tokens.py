from fastapi import HTTPException

from app.auth.dependencies import get_current_actor
from app.auth.users import UserRole, get_user_for_token
from app.config import Settings
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.user import User
from app.services.users.in_memory import InMemoryUserService


def test_static_token_resolves_to_configured_user_id_and_canonical_role() -> None:
    settings = Settings(
        _env_file=None,
        storage_backend="memory",
        CLIENT_TEST_TOKEN="client-token",
        CLIENT_TEST_USER_ID=42,
        PROVIDER_TEST_TOKEN="",
        ADMIN_TEST_TOKEN="",
    )

    principal = get_user_for_token("client-token", settings)

    assert principal is not None
    assert principal.user_id == 42
    assert principal.role is UserRole.CLIENT
    assert get_user_for_token("invalid-token", settings) is None


def test_current_actor_requires_a_matching_persisted_user() -> None:
    store = InMemoryStore()
    actor = User(
        id=42,
        email="client@example.com",
        full_name="A Client",
        role=Role.CLIENT,
    )
    store.users[actor.id] = actor
    service = InMemoryUserService(store)

    assert (
        get_current_actor(
            get_user_for_token(
                "client-token",
                Settings(
                    _env_file=None,
                    storage_backend="memory",
                    CLIENT_TEST_TOKEN="client-token",
                    CLIENT_TEST_USER_ID=42,
                    PROVIDER_TEST_TOKEN="",
                    ADMIN_TEST_TOKEN="",
                ),
            ),
            service,
        )
        is actor
    )

    try:
        get_current_actor(
            get_user_for_token(
                "client-token",
                Settings(
                    _env_file=None,
                    storage_backend="memory",
                    CLIENT_TEST_TOKEN="client-token",
                    CLIENT_TEST_USER_ID=43,
                    PROVIDER_TEST_TOKEN="",
                    ADMIN_TEST_TOKEN="",
                ),
            ),
            service,
        )
    except HTTPException as error:
        assert error.status_code == 401
    else:
        raise AssertionError("A token mapped to a missing actor must be rejected")
