"""Database queries and persistence operations for planned meal items."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.planned_meal_items import PlannedMealItem
from app.schemas.planned_meal_items import PlannedMealItemUpdate


class PlannedMealItemRepository:
    """Encapsulate SQLAlchemy operations for planned meal items."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_meal_id(self, meal_id: int) -> list[PlannedMealItem]:
        """Return a meal's items ordered by their primary key."""
        statement = (
            select(PlannedMealItem)
            .where(PlannedMealItem.planned_meal_id == meal_id)
            .order_by(PlannedMealItem.id)
        )
        return list(self.session.scalars(statement).all())

    def get_by_id(self, item_id: int) -> PlannedMealItem | None:
        """Return a planned meal item by ID, or None when absent."""
        return self.session.get(PlannedMealItem, item_id)

    def get_for_meal(
        self,
        meal_id: int,
        item_id: int,
    ) -> PlannedMealItem | None:
        """Return an item only when it belongs to the specified meal."""
        statement = select(PlannedMealItem).where(
            PlannedMealItem.id == item_id,
            PlannedMealItem.planned_meal_id == meal_id,
        )
        return self.session.scalar(statement)

    def add(self, item: PlannedMealItem) -> PlannedMealItem:
        """Stage a meal item and flush generated fields."""
        self.session.add(item)
        self.session.flush()
        return item

    def replace(
        self,
        item: PlannedMealItem,
        item_update: PlannedMealItemUpdate,
    ) -> PlannedMealItem:
        """Copy replacement fields onto an existing meal item."""
        for field, value in item_update.model_dump().items():
            setattr(item, field, value)
        self.session.flush()
        self.session.refresh(item)
        return item

    def delete(self, item: PlannedMealItem) -> None:
        """Stage planned meal item deletion and flush."""
        self.session.delete(item)
        self.session.flush()
