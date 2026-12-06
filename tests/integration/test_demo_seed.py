import pytest
from sqlalchemy.orm import Session, sessionmaker

from scripts.seed_demo_data import _seed

pytestmark = pytest.mark.integration


def test_demo_seed_creates_data_once_and_reuses_it(
    database_session_factory: sessionmaker[Session],
) -> None:
    with database_session_factory.begin() as session:
        first_created, first_user_ids = _seed(session)

    with database_session_factory.begin() as session:
        second_created, second_user_ids = _seed(session)

    assert first_created == {
        "users": 4,
        "assignments": 1,
        "foods": 2,
        "goals": 1,
        "meal plans": 1,
        "meals": 2,
        "meal items": 2,
    }
    assert second_created == {record_type: 0 for record_type in first_created}
    assert second_user_ids == first_user_ids
