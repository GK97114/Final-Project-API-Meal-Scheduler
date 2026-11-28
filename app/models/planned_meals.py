"""SQLAlchemy ORM model for planned meals."""

from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import MealStatus, MealType


class PlannedMeal(Base):
    """Map a scheduled meal within a meal plan to the database."""

    __tablename__ = "planned_meals"
    __table_args__ = (
        UniqueConstraint(
            "meal_plan_id",
            "meal_date",
            "meal_type",
            name="uq_planned_meals_plan_date_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meal_plan_id: Mapped[int] = mapped_column(
        ForeignKey("meal_plans.id", ondelete="RESTRICT"),
        nullable=False,
    )
    meal_date: Mapped[date] = mapped_column(Date, nullable=False)
    meal_type: Mapped[MealType] = mapped_column(
        SAEnum(
            MealType,
            name="meal_type",
            values_callable=lambda meal_type_enum: [
                member.value for member in meal_type_enum
            ],
        ),
        nullable=False,
    )
    status: Mapped[MealStatus] = mapped_column(
        SAEnum(
            MealStatus,
            name="meal_status",
            values_callable=lambda meal_status_enum: [
                member.value for member in meal_status_enum
            ],
        ),
        nullable=False,
        server_default=MealStatus.PLANNED.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
