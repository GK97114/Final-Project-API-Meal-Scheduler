"""In-memory implementation of the user service."""

from datetime import UTC, datetime

from pwdlib import PasswordHash

from app.exceptions import DuplicateUserError, NotFoundError, UserInUseError
from app.in_memory_store import InMemoryStore
from app.models.enums import Role
from app.models.user import User
from app.schemas.users import UserCreate, UserUpdate

from .base import UserService


class InMemoryUserService(UserService):
    """Implement user service using in-memory storage."""

    def __init__(self, store: InMemoryStore):
        self.store = store
        self.password_hash = PasswordHash.recommended()

    def list_users(self) -> list[User]:
        with self.store.lock:
            return list(self.store.users.values())

    def get_user(self, user_id: int) -> User:
        with self.store.lock:
            user = self.store.users.get(user_id)
            if not user:
                raise NotFoundError(f"User with id {user_id} not found")
            return user

    def create_user(self, user_create: UserCreate) -> User:
        with self.store.lock:
            email = str(user_create.email)
            if any(
                user.email.casefold() == email.casefold()
                for user in self.store.users.values()
            ):
                raise DuplicateUserError(f"User with email {email} already exists")
            user_id = max(self.store.users.keys(), default=0) + 1
            now = datetime.now(UTC)
            user = User(
                id=user_id,
                email=email,
                full_name=user_create.full_name,
                password_hash=self.password_hash.hash(
                    user_create.password.get_secret_value()
                ),
                role=Role.CLIENT,
                created_at=now,
                updated_at=now,
            )
            self.store.users[user_id] = user
            return user

    def update_user(self, user_id: int, user_update: UserUpdate) -> User:
        with self.store.lock:
            user = self.store.users.get(user_id)
            if not user:
                raise NotFoundError(f"User with id {user_id} not found")
            updated_data = user_update.model_dump(exclude_unset=True)
            email = updated_data.get("email")
            if email is not None and any(
                other_id != user_id and other.email.casefold() == str(email).casefold()
                for other_id, other in self.store.users.items()
            ):
                raise DuplicateUserError(f"User with email {email} already exists")
            for field, value in updated_data.items():
                setattr(user, field, value)
            user.updated_at = datetime.now(UTC)
            return user

    def delete_user(self, user_id: int) -> None:
        with self.store.lock:
            if user_id not in self.store.users:
                raise NotFoundError(f"User with id {user_id} not found")
            is_referenced = (
                any(food.owner_id == user_id for food in self.store.foods.values())
                or any(
                    assignment.provider_id == user_id or assignment.client_id == user_id
                    for assignment in self.store.provider_clients.values()
                )
                or any(
                    goal.client_id == user_id
                    for goal in self.store.nutrition_goals.values()
                )
                or any(
                    plan.client_id == user_id for plan in self.store.meal_plans.values()
                )
            )
            if is_referenced:
                raise UserInUseError(
                    f"User with id {user_id} is referenced by other resources and cannot be deleted"
                )
            del self.store.users[user_id]
