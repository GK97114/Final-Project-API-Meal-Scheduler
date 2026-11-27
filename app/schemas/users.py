from datetime import datetime

from pydantic import EmailStr, Field, SecretStr

from app.models.enums import Role
from app.schemas.base import SchemaBase


class UserCreate(SchemaBase):
    """Validate fields for creating a user."""
    email: EmailStr = Field(
        examples=["client@example.com"],
    )
    full_name: str = Field(
        min_length=1,
        max_length=120,
        examples=["Jordan Lee"],
    )
    password: SecretStr = Field(
        min_length=8,
        max_length=128,
        examples=["example-password-123"],
    )


class UserUpdate(SchemaBase):
    """Validate fields for updating a user."""
    email: EmailStr = Field(
        examples=["client@example.com"],
    )
    full_name: str = Field(
        min_length=1,
        max_length=120,
        examples=["Jordan Lee"],
    )


class UserResponse(SchemaBase):
    """Describe a user returned by the API."""
    id: int = Field(gt=0, examples=[1])
    email: EmailStr = Field(examples=["client@example.com"])
    full_name: str = Field(examples=["Jordan Lee"])
    role: Role = Field(examples=[Role.CLIENT])
    created_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
    updated_at: datetime = Field(
        examples=["2026-01-15T12:00:00Z"],
    )
