from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaBase


class PlannedMealItemBase(SchemaBase):
    food_id: int = Field(
        gt=0,
        examples=[12],
    )
    servings: Decimal = Field(
        gt=0,
        max_digits=8,
        decimal_places=3,
        examples=[Decimal("1.5")],
    )


class PlannedMealItemCreate(PlannedMealItemBase):
    pass


class PlannedMealItemUpdate(PlannedMealItemBase):
    pass


class PlannedMealItemResponse(PlannedMealItemBase):
    id: int = Field(gt=0, examples=[1])
    planned_meal_id: int = Field(gt=0, examples=[7])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
