"""Domain errors raised by services."""


class NotFoundError(Exception):
    """Raised when a requested resource is not found. (HTTP 404)"""


class ConflictError(Exception):
    """Raised when a conflict occurs, such as a duplicate resource. (HTTP 409)"""


class ForbiddenError(Exception):
    """Raised when the caller is not allowed to perform an operation. (HTTP 403)"""


class FoodInUseError(ConflictError):
    """Raised when a food item is in use and cannot be deleted. (HTTP 409)"""


class DuplicateUserError(ConflictError):
    """Raised when attempting to create a user that already exists. (HTTP 409)"""


class UserInUseError(ConflictError):
    """Raised when a user is referenced by other resources and cannot be deleted."""


class ActiveMealPlanConflictError(ConflictError):
    """Raised when a client already has another active meal plan."""


class MealPlanNotEmptyError(ConflictError):
    """Raised when deleting a meal plan that still contains planned meals."""


class MealPlanDateConflictError(ConflictError):
    """Raised when changing plan dates would exclude one of its planned meals."""


class MealSlotConflictError(ConflictError):
    """Raised when a plan already has a meal for the requested date and type."""


class MealOutsidePlanError(ConflictError):
    """Raised when a meal date falls outside its plan's date range."""


class InvalidTransitionError(ConflictError):
    """Raised when a meal status cannot transition from its current state."""


class FutureMealError(ConflictError):
    """Raised when attempting to mark a future meal as eaten."""


class MealFinalizedError(ConflictError):
    """Raised when changing or deleting a meal that is no longer planned."""


class ClientNotAssignedError(NotFoundError):
    """Raised when a provider attempts to access an unassigned client's resource."""
