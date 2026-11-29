"""Domain errors raised by services."""

class NotFoundError(Exception):
    """Raised when a requested resource is not found. (HTTP 404)"""

class ConflictError(Exception):
    """Raised when a conflict occurs, such as a duplicate resource. (HTTP 409)"""

