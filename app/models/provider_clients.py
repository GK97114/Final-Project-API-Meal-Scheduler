"""SQLAlchemy ORM model for provider clients."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, Column, DateTime

from app.models.base import Base

class ProviderClient(Base):
    """Map provider client objects to the database."""
    __tablename__ = "provider_clients"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    provider_id: int = Column(ForeignKey("providers.id"), nullable=False)
    client_id: int = Column(ForeignKey("clients.id"), nullable=False)
    created_at: DateTime = Column(DateTime, nullable=False)
    updated_at: DateTime = Column(DateTime, nullable=False)