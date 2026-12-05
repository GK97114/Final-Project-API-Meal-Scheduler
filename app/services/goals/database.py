"""Relational database implementation of nutrition-goal operations."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.exceptions import ConflictError, NotFoundError
from app.models.enums import Role
from app.models.nutrition_goals import NutritionGoal
from app.models.user import User
from app.repositories.goals import GoalRepository
from app.repositories.users import UserRepository
from app.schemas.nutrition_goals import NutritionGoalUpdate
from app.services.access import (
    require_client_manage_access_database,
    require_client_read_access_database,
)

from .base import GoalService


class DatabaseGoalService(GoalService):
    """Read and update client nutrition goals using SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_goal(self, client_id: int, actor: User) -> NutritionGoal:
        with self._session_factory() as session:
            require_client_read_access_database(session, actor, client_id)
            self._require_client(session, client_id)
            goal = GoalRepository(session).get_by_client_id(client_id)
            if goal is None:
                raise NotFoundError(f"Nutrition goal for client {client_id} not found")
            return goal

    def set_goal(
        self,
        client_id: int,
        goal_update: NutritionGoalUpdate,
        actor: User,
    ) -> NutritionGoal:
        try:
            with self._session_factory.begin() as session:
                require_client_manage_access_database(session, actor, client_id)
                self._require_client(session, client_id)
                goals = GoalRepository(session)
                goal = goals.get_by_client_id(client_id)
                if goal is None:
                    goal = NutritionGoal(
                        client_id=client_id,
                        **goal_update.model_dump(),
                    )
                    return goals.add(goal)
                return goals.replace(goal, goal_update)
        except IntegrityError:
            raise ConflictError(
                f"Nutrition goal for client {client_id} changed concurrently; retry the request."
            ) from None

    @staticmethod
    def _require_client(session: Session, client_id: int) -> User:
        client = UserRepository(session).get_by_id(client_id)
        if client is None or client.role is not Role.CLIENT:
            raise NotFoundError(f"Client with id {client_id} not found")
        return client
