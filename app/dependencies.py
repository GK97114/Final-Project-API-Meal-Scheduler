"""FastAPI dependencies that expose app services to HTTP routes."""

from fastapi import Request

from app.config import Settings
from app.services.food import FoodService
from app.services.goals import GoalService
from app.services.meal_plans import MealPlanService
from app.services.meals import PlannedMealService
from app.services.provider_clients import ProviderClientService
from app.services.users import UserService


def get_settings(request: Request) -> Settings:
    """Return the application settings from the request context."""
    return request.app.state.settings


def get_food_service(request: Request) -> FoodService:
    """Return the food service from the request context."""
    return request.app.state.food_service


def get_goal_service(request: Request) -> GoalService:
    """Return the goal service from the request context."""
    return request.app.state.goal_service


def get_meal_plan_service(request: Request) -> MealPlanService:
    """Return the meal plan service from the request context."""
    return request.app.state.meal_plan_service


def get_planned_meal_service(request: Request) -> PlannedMealService:
    """Return the planned meal service from the request context."""
    return request.app.state.planned_meal_service


def get_provider_client_service(request: Request) -> ProviderClientService:
    """Return the provider-client service from the request context."""
    return request.app.state.provider_client_service


def get_user_service(request: Request) -> UserService:
    """Return the user service from the request context."""
    return request.app.state.user_service
