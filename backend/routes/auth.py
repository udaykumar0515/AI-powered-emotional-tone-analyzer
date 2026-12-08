"""
routes/auth.py – Registration, login, and role-based access endpoints.

POST /auth/register        – create a new standard user account
POST /auth/register-admin  – create an admin account using ADMIN_SETUP_KEY
POST /auth/login           – verify credentials, return JWT
GET  /auth/me              – return the authenticated user's identity
"""

import hmac
import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database import get_db
from backend.models.db_models import User
from backend.models.schemas import (
    RegisterRequest,
    AdminRegisterRequest,
    LoginRequest,
    TokenResponse,
    UserOut,
)
from backend.services.auth import hash_password, verify_password, create_access_token, decode_token

router = APIRouter(prefix="/auth", tags=["auth"])
_bearer = HTTPBearer()


def _is_admin_email(email: str) -> bool:
    raw = os.getenv("ADMIN_EMAILS", "")
    admins = {e.strip().lower() for e in raw.split(",") if e.strip()}
    return (email or "").strip().lower() in admins


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency that resolves the JWT bearer token to a User ORM object.
    Raises 401 for missing, invalid, expired, or unrecognised tokens.
    """
    token = credentials.credentials
    email = decode_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )
    if _is_admin_email(user.email) and user.role != "admin":
        user.role = "admin"
        db.commit()
        db.refresh(user)
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency restricting endpoint access strictly to administrator accounts."""
    if current_user.role != "admin" and not _is_admin_email(current_user.email):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> UserOut:
    """Create a new user account (promotes automatically if listed in ADMIN_EMAILS)."""
    email_lower = body.email.lower()
    user = User(
        name=body.name,
        email=email_lower,
        password_hash=hash_password(body.password),
        role="admin" if _is_admin_email(email_lower) else "user",
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )
    return user


@router.post(
    "/register-admin",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register an administrator account using ADMIN_SETUP_KEY",
)
def register_admin(body: AdminRegisterRequest, db: Session = Depends(get_db)) -> UserOut:
    """Create a new admin user after verifying the server's ADMIN_SETUP_KEY."""
    configured_key = os.getenv("ADMIN_SETUP_KEY", "").strip()
    if not configured_key or not hmac.compare_digest(body.admin_setup_key.strip(), configured_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin setup key.",
        )

    user = User(
        name=body.name,
        email=body.email.lower(),
        password_hash=hash_password(body.password),
        role="admin",
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and obtain a JWT",
)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Verify credentials and return a bearer token."""
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if _is_admin_email(user.email) and user.role != "admin":
        user.role = "admin"
        db.commit()
    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Return the authenticated user's profile",
)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return basic identity info (including role) for the bearer-token holder."""
    return current_user
