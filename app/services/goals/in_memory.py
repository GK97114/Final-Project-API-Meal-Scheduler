"""In-memory implementation of nutrition-goal operations."""

from datetime import UTC, datetime

from app.exceptions import NotFoundError
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.nutrition_goals import NutritionGoal
from app.models.user import User
from app.schemas.nutrition_goals import NutritionGoalUpdate
from app.services.access import require_client_manage_access, require_client_read_access

from .base import GoalService


class InMemoryGoalService(GoalService):
    """Read and update client nutrition goals in the shared in-memory store."""

    def __init__(self, store: InMemoryStore):
        self.store = store

    def get_goal(self, client_id: int, actor: User) -> NutritionGoal:
        with self.store.lock:
            require_client_read_access(self.store, actor, client_id)
            self._require_client(client_id)
            for goal in self.store.nutrition_goals.values():
                if goal.client_id == client_id:
                    return goal
            raise NotFoundError(f"Nutrition goal for client {client_id} not found")

    def set_goal(
        self,
        client_id: int,
        goal_update: NutritionGoalUpdate,
        actor: User,
    ) -> NutritionGoal:
        with self.store.lock:
            require_client_manage_access(self.store, actor, client_id)
            self._require_client(client_id)
            goal = next(
                (
                    current
                    for current in self.store.nutrition_goals.values()
                    if current.client_id == client_id
                ),
                None,
            )
            now = datetime.now(UTC)
            if goal is None:
                goal_id = max(self.store.nutrition_goals.keys(), default=0) + 1
                goal = NutritionGoal(
                    id=goal_id,
                    client_id=client_id,
                    created_at=now,
                    updated_at=now,
                    **goal_update.model_dump(),
                )
                self.store.nutrition_goals[goal_id] = goal
                return goal

            for field, value in goal_update.model_dump().items():
                setattr(goal, field, value)
            goal.updated_at = now
            return goal

    def _require_client(self, client_id: int) -> User:
        client = self.store.users.get(client_id)
        if client is None or client.role is not Role.CLIENT:
            raise NotFoundError(f"Client with id {client_id} not found")
        return client
