from datetime import date, datetime

from pydantic import Field

from app.models.enums import MealStatus, MealType
from app.schemas.base import SchemaBase


class PlannedMealCreate(SchemaBase):
    meal_date: date = Field(
        examples=["2026-01-20"],
    )
    meal_type: MealType = Field(
        examples=[MealType.LUNCH],
    )


class PlannedMealResponse(SchemaBase):
    id: int = Field(gt=0, examples=[7])
    meal_plan_id: int = Field(gt=0, examples=[3])
    meal_date: date = Field(examples=["2026-01-20"])
    meal_type: MealType = Field(examples=[MealType.LUNCH])
    status: MealStatus = Field(examples=[MealStatus.PLANNED])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
