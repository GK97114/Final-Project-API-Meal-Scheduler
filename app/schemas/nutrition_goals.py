from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaBase


class NutritionGoalUpdate(SchemaBase):
    daily_calorie_target: Decimal = Field(
        gt=0,
        max_digits=8,
        decimal_places=2,
        examples=[Decimal(2000)],
    )
    daily_protein_target_g: Decimal = Field(
        gt=0,
        max_digits=7,
        decimal_places=2,
        examples=[Decimal(120)],
    )


class NutritionGoalResponse(NutritionGoalUpdate):
    client_id: int = Field(gt=0, examples=[2])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
