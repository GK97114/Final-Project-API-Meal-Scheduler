"""Pydantic schema for the health check response."""

from app.schemas.base import SchemaBase


class HealthResponse(SchemaBase):
    """Describe the health check response."""

    status: str
