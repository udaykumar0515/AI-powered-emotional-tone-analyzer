"""
routes/profile.py – Authenticated profile endpoints.

GET  /profile/        – retrieve the current user's profile
PUT  /profile/        – update the current user's name

Access control: each route resolves the caller's identity from the JWT.
A user can only read and update their own profile – no user ID is accepted
from the request body or URL.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import User
from backend.models.schemas import UserOut, ProfileUpdateRequest
from backend.routes.auth import get_current_user

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get(
    "/",
    response_model=UserOut,
    summary="Retrieve the authenticated user's profile",
)
def get_profile(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return name, email, and registration date for the bearer-token holder."""
    return current_user


@router.put(
    "/",
    response_model=UserOut,
    summary="Update the authenticated user's name",
)
def update_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """
    Update profile fields (name, age, gender, occupation, wellness_goal)
    for the authenticated bearer-token holder. Email changes are not supported.
    """
    current_user.name = body.name
    if "age" in body.model_fields_set:
        current_user.age = body.age
    if "gender" in body.model_fields_set:
        current_user.gender = body.gender
    if "occupation" in body.model_fields_set:
        current_user.occupation = body.occupation
    if "wellness_goal" in body.model_fields_set:
        current_user.wellness_goal = body.wellness_goal
    try:
        db.commit()
        db.refresh(current_user)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save profile changes.",
        )
    return current_user


@router.delete(
    "/",
    summary="Delete authenticated user account and all associated records",
)
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Permanently delete the user account and cascade-remove all analyses and habits."""
    user_id = current_user.id
    db.delete(current_user)
    db.commit()
    return {"status": "account_deleted", "user_id": user_id}
