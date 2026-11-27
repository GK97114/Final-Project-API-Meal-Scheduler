from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    PROVIDER = "provider"
    CLIENT = "client"


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"


class MealStatus(str, Enum):
    PLANNED = "planned"
    EATEN = "eaten"
    SKIPPED = "skipped"
