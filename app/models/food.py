"""SQLAlchemy ORM model for food items."""

from __future__ import annotations

from sqlalchemy import Column, Integer, String, DateTime

from app.models.base import Base

class Food(Base):
    """Map food item objects to the database."""
    __tablename__ = "food"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String, nullable=False)