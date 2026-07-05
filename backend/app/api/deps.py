"""Shared API dependencies: DB session and (optionally enforced) JWT auth."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.base import get_db
from app.db.models import User

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """Resolve the authenticated user. When AUTH_ENABLED=false, auth is optional
    (endpoints stay open for demos) but a valid token still identifies the user."""
    if credentials is None:
        if settings.AUTH_ENABLED:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        if settings.AUTH_ENABLED:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
        return None
    user = db.query(User).filter(User.email == payload.get("sub")).first()
    if settings.AUTH_ENABLED and (user is None or not user.is_active):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return user


def require_operator(user: User | None = Depends(get_current_user)) -> User | None:
    """Mutating endpoints require operator/admin role when auth is enforced."""
    if settings.AUTH_ENABLED and (user is None or user.role not in {"admin", "operator"}):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Operator role required")
    return user
