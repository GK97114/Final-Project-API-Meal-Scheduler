from datetime import datetime

from pydantic import Field

from app.schemas.base import SchemaBase


class ProviderClientCreate(SchemaBase):
    """Validate fields for creating a provider-client relationship."""
    client_id: int = Field(
        gt=0,
        description="ID of the client to assign to the provider.",
        examples=[2],
    )


class ProviderClientResponse(SchemaBase):
    """Describe a provider-client relationship returned by the API."""
    provider_id: int = Field(gt=0, examples=[1])
    client_id: int = Field(gt=0, examples=[2])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
