"""Translate app outcomes into HTTP responses for API routes."""

from fastapi import HTTPException, status


def duplicate_user():
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT, detail="User already exists."
    )


def user_not_found():
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")


def user_in_use():
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="User cannot be deleted while referenced by other resources.",
    )


def food_not_found():
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found.")


def food_in_use():
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Food cannot be deleted while referenced by planned meals.",
    )


def meal_plan_not_found():
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan not found."
    )


def client_not_found():
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Client not found."
    )


def meal_plan_conflict():
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Meal plan change conflicts with existing plans or scheduled meals.",
    )


def resource_not_found():
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="The requested resource was not found.",
    )


def resource_forbidden():
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions for this endpoint.",
    )


def resource_conflict():
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="The request conflicts with the current resource state.",
    )
