from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaBase


class FoodBase(SchemaBase):
    """Define fields shared by all food schemas."""
    name: str = Field(
        min_length=1,
        max_length=120,
        examples=["Rolled oats"],
    )
    brand: str | None = Field(
        default=None,
        max_length=120,
        examples=["Example Foods"],
    )
    serving_size: str = Field(
        min_length=1,
        max_length=120,
        examples=["1/2 cup (40 g)"],
    )
    calories_per_serving: Decimal = Field(
        ge=0,
        max_digits=8,
        decimal_places=2,
        examples=[150],
    )
    protein_g: Decimal = Field(
        ge=0,
        max_digits=8,
        decimal_places=2,
        examples=[5],
    )
    carbs_g: Decimal = Field(
        ge=0,
        max_digits=8,
        decimal_places=2,
        examples=[27],
    )
    fat_g: Decimal = Field(
        ge=0,
        max_digits=8,
        decimal_places=2,
        examples=[3],
    )


class FoodCreate(FoodBase):
    """Validate fields for creating a food."""
    pass


class FoodUpdate(FoodBase):
    """Validate fields for updating a food."""
    pass


class FoodResponse(FoodBase):
    """Describe a food returned by the API."""
    id: int = Field(gt=0, examples=[12])
    owner_id: int | None = Field(
        default=None,
        description="Owner ID for a personal food; null for a shared catalog food.",
        examples=[2],
    )
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
