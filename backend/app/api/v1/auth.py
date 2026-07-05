"""Auth endpoints: login, register (admin-gated when auth enforced), whoami."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.base import get_db
from app.db.models import AuditLog, User
from app.schemas import LoginIn, TokenOut, UserCreate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")
    db.add(AuditLog(actor=user.email, action="login", detail="successful login"))
    db.commit()
    return TokenOut(access_token=create_access_token(user.email, user.role), user=UserOut.model_validate(user))


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db),
             current: User | None = Depends(get_current_user)):
    if settings.AUTH_ENABLED and (current is None or current.role != "admin"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only admins can register users")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(email=payload.email, hashed_password=hash_password(payload.password), role=payload.role)
    db.add(user)
    db.add(AuditLog(actor=current.email if current else "system", action="user_created", detail=payload.email))
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut | None)
def me(current: User | None = Depends(get_current_user)):
    return current
