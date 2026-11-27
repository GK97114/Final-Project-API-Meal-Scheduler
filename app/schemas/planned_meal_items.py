from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaBase


class PlannedMealItemBase(SchemaBase):
    """Define fields shared by all planned meal item schemas."""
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
    """Validate fields for creating a planned meal item."""
    pass


class PlannedMealItemUpdate(PlannedMealItemBase):
    """Validate fields for updating a planned meal item."""
    pass


class PlannedMealItemResponse(PlannedMealItemBase):
    """Describe a planned meal item returned by the API."""
    id: int = Field(gt=0, examples=[1])
    planned_meal_id: int = Field(gt=0, examples=[7])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
