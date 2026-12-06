from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  # Register mapped classes.
from app.config import Settings, StorageBackend
from app.database.session import create_database
from app.in_memory_store import InMemoryStore
from app.models.base import Base
from app.routers import foods, goals, meal_plans, meals, provider_clients, users
from app.schemas.health import HealthResponse
from app.services.food import DatabaseFoodService, InMemoryFoodService
from app.services.goals import DatabaseGoalService, InMemoryGoalService
from app.services.meal_plans import DatabaseMealPlanService, InMemoryMealPlanService
from app.services.meals import DatabasePlannedMealService, InMemoryPlannedMealService
from app.services.provider_clients import (
    DatabaseProviderClientService,
    InMemoryProviderClientService,
)
from app.services.users import DatabaseUserService, InMemoryUserService

tags_metadata = [
    {"name": "Health", "description": "Health check endpoint."},
    {"name": "Users", "description": "Operations related to users."},
    {"name": "Foods", "description": "Operations related to foods."},
    {"name": "Meal Plans", "description": "Operations related to meal plans."},
    {"name": "Meals", "description": "Operations related to meals."},
    {"name": "Goals", "description": "Operations related to goals."},
    {"name": "Provider Clients", "description": "Provider-client assignments."},
]


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Choose and build the storage backend services once at startup."""
    settings = Settings()
    application.state.settings = settings
    database = None

    if settings.storage_backend is StorageBackend.MEMORY:
        store = InMemoryStore()
        application.state.food_service = InMemoryFoodService(store)
        application.state.user_service = InMemoryUserService(store)
        application.state.planned_meal_service = InMemoryPlannedMealService(store)
        application.state.meal_plan_service = InMemoryMealPlanService(store)
        application.state.goal_service = InMemoryGoalService(store)
        application.state.provider_client_service = InMemoryProviderClientService(store)
    elif settings.storage_backend is StorageBackend.DATABASE:
        database = create_database(settings)
        Base.metadata.create_all(bind=database.engine)
        application.state.food_service = DatabaseFoodService(database.session_factory)
        application.state.user_service = DatabaseUserService(database.session_factory)
        application.state.planned_meal_service = DatabasePlannedMealService(
            database.session_factory
        )
        application.state.meal_plan_service = DatabaseMealPlanService(
            database.session_factory
        )
        application.state.goal_service = DatabaseGoalService(database.session_factory)
        application.state.provider_client_service = DatabaseProviderClientService(
            database.session_factory
        )

    yield

    if database is not None:
        database.engine.dispose()


app = FastAPI(
    title="Diet Scheduler API",
    version="0.1.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

for router in (
    users.router,
    foods.router,
    goals.router,
    meal_plans.router,
    meals.router,
    provider_clients.router,
):
    app.include_router(router)


@app.get("/health", tags=["Health"], response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(status="ok")
