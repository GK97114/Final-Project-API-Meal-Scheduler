"""Tests for the database user service."""

from unittest.mock import Mock

import pytest

from app.exceptions import DuplicateUserError
from app.repositories.users import UserRepository
from app.services.users.database import _ensure_unique


def test_ensure_unique_allows_an_email_not_in_use() -> None:
    users = Mock(spec=UserRepository)
    users.get_by_email.return_value = None

    _ensure_unique(users, "client@example.com")

    users.get_by_email.assert_called_once_with("client@example.com")


def test_ensure_unique_rejects_an_email_owned_by_another_user() -> None:
    users = Mock(spec=UserRepository)
    users.get_by_email.return_value = Mock(id=8)

    with pytest.raises(DuplicateUserError):
        _ensure_unique(users, "client@example.com")


def test_ensure_unique_allows_the_current_user_to_keep_their_email() -> None:
    users = Mock(spec=UserRepository)
    users.get_by_email.return_value = Mock(id=8)

    _ensure_unique(users, "client@example.com", exclude_user_id=8)
