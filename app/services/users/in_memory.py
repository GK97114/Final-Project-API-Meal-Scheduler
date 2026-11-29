"""In-memory implementation of the user service."""

from app.exceptions import NotFoundError, DuplicateUserError

from app.in_memory_store import InMemoryStore
from app.models.user import User
from app.schemas.users import UserCreate, UserUpdate
from .base import UserService

class InMemoryUserService(UserService):
    """Implement user service using in-memory storage."""

    def __init__(self, store: InMemoryStore):
        self.store = store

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
            if any(user.email == user_create.email for user in self.store.users.values()):
                raise DuplicateUserError(f"User with email {user_create.email} already exists")
            user_id = max(self.store.users.keys(), default=0) + 1
            user = User(id=user_id, **user_create.dict())
            self.store.users[user_id] = user
            return user

    def update_user(self, user_id: int, user_update: UserUpdate) -> User:
        with self.store.lock:
            user = self.store.users.get(user_id)
            if not user:
                raise NotFoundError(f"User with id {user_id} not found")
            updated_user = user.copy(update=user_update.dict(exclude_unset=True))
            self.store.users[user_id] = updated_user
            return updated_user

    def delete_user(self, user_id: int) -> None:
        with self.store.lock:
            if user_id not in self.store.users:
                raise NotFoundError(f"User with id {user_id} not found")
            del self.store.users[user_id]