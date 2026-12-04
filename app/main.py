from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models
from app.config import Settings, StorageBackend
from app.database.session import create_database
from app.in_memory_store import InMemoryStore
from app.models.base import Base
from app.services.food import FoodService, InMemoryFoodService
from app.services.goals import GoalService, InMemoryGoalService
from app.services.meal_plans import MealPlanService, InMemoryMealPlanService
from app.services.meals import PlannedMealService, InMemoryPlannedMealService
from app.services.users import UserService, InMemoryUserService

tags_metadata = [
    {"name": "Health", "description": "Health check endpoint."},
    {"name": "Users", "description": "Operations related to users."},
    {"name": "Foods", "description": "Operations related to foods."},
    {"name": "Meal Plans", "description": "Operations related to meal plans."},
    {"name": "Meals", "description": "Operations related to meals."},
    {"name": "Goals", "description": "Operations related to goals."},
]

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Choose and build the storage backend services once at startup."""
    settings = Settings()
    application.state.settings = settings
    database = None

    if settings.storage_backend is StorageBackend.MEMORY:
        store = InMemoryStore()
        application.state.food_service =  InMemoryFoodService(store)
        application.state.user_service = InMemoryUserService(store)
        application.state.planned_meal_service = InMemoryPlannedMealService(store)
        application.state.meal_plan_service = InMemoryMealPlanService(store)
        application.state.goals_service = InMemoryGoalService(store)
    elif settings.storage_backend is StorageBackend.DATABASE:
        database = create_database(settings)
        Base.metadata.create_all(bind=database.engine)
        application.state.food_service = DatabaseFoodService(database)
        application.state.user_service = DatabaseUserService(database)
        application.state.planned_meal_service = DatabaseMealService(database)
        application.state.meal_plan_service = DatabaseMealPlanService(database)
        application.state.goals_service = DatabaseGoalsService(database)

    yield

    if database is not None:
        database.engine.dispose()

app = FastAPI(
    title="Diet Scheduler API",
    version="0.1.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# Include routers here once they are built

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}