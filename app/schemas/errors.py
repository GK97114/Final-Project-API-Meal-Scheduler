"""Pydantic schemas used for error responses."""

from pydantic import BaseModel

class ErrorResponse(BaseModel):
    """Describe the JSON structure for an HTTP error response."""
    detail: str