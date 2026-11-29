"""Domain errors raised by services."""

class NotFoundError(Exception):
    """Raised when a requested resource is not found. (HTTP 404)"""

class ConflictError(Exception):
    """Raised when a conflict occurs, such as a duplicate resource. (HTTP 409)"""

class FoodInUseError(Exception):
    """Raised when a food item is in use and cannot be deleted. (HTTP 409)"""

class DuplicateUserError(Exception):
    """Raised when attempting to create a user that already exists. (HTTP 409)"""