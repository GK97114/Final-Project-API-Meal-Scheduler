"""SQLAlchemy ORM model for planned meal items."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, Column, DateTime

from app.models.base import Base

class PlannedMealItem(Base):
    """Map planned meal objects to the database."""
    __tablename__ = "planned_meal_items"