"""SQLAlchemy ORM model for planned meal items."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PlannedMealItem(Base):
    """Map a food and serving amount included in a planned meal."""

    __tablename__ = "planned_meal_items"
    __table_args__ = (
        CheckConstraint("servings > 0", name="ck_planned_meal_items_servings_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    planned_meal_id: Mapped[int] = mapped_column(
        ForeignKey("planned_meals.id", ondelete="CASCADE"),
        nullable=False,
    )
    food_id: Mapped[int] = mapped_column(ForeignKey("foods.id"), nullable=False)
    servings: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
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
