from datetime import date, datetime

from pydantic import Field, model_validator

from app.schemas.base import SchemaBase


class MealPlanDates(SchemaBase):
    """Define the date range for a meal plan."""

    start_date: date = Field(examples=["2026-01-01"])
    end_date: date = Field(examples=["2026-01-31"])

    @model_validator(mode="after")
    def validate_date_range(self) -> "MealPlanDates":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class MealPlanCreate(MealPlanDates):
    """Validate fields for creating a meal plan."""

    client_id: int = Field(
        gt=0,
        examples=[2],
    )
    is_active: bool = Field(
        default=False,
        examples=[False],
    )


class MealPlanUpdate(MealPlanDates):
    """Validate fields for updating a meal plan."""

    is_active: bool = Field(
        examples=[True],
    )


class MealPlanResponse(MealPlanDates):
    """Describe a meal plan returned by the API."""

    id: int = Field(gt=0, examples=[3])
    client_id: int = Field(gt=0, examples=[2])
    is_active: bool = Field(examples=[True])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
