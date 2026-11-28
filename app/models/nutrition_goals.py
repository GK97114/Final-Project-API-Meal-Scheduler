"""SQLAlchemy ORM model for client nutrition goals."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class NutritionGoal(Base):
    """Map one current set of nutrition targets for a client."""

    __tablename__ = "nutrition_goals"
    __table_args__ = (
        UniqueConstraint("client_id", name="uq_nutrition_goals_client"),
        CheckConstraint(
            "daily_calorie_target > 0",
            name="ck_nutrition_goals_calories_positive",
        ),
        CheckConstraint(
            "daily_protein_target_g > 0",
            name="ck_nutrition_goals_protein_positive",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    daily_calorie_target: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
    )
    daily_protein_target_g: Mapped[Decimal] = mapped_column(
        Numeric(7, 2),
        nullable=False,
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
