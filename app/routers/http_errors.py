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
