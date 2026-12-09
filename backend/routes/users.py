"""User authentication, registration, profile management, and password routes."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
    write_audit_log,
)
from backend.schemas import (
    PasswordChangeRequest,
    TokenResponse,
    UserLogin,
    UserProfileUpdate,
    UserPublicOut,
    UserRegister,
)
from database.database import get_db
from database.models import User


router = APIRouter(prefix="/api", tags=["Users & Authentication"])


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    existing = (
        db.query(User)
        .filter((func.lower(User.email) == payload.email) | (User.mobile == payload.mobile))
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or mobile number already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email,
        mobile=payload.mobile,
        password_hash=hash_password(payload.password),
        role="citizen",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    write_audit_log(db, action="user_register", target=user.email, actor=user, request=request)
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=UserPublicOut.model_validate(user))


@router.post("/auth/login", response_model=TokenResponse)
def login_user(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    ident = payload.identifier.strip().lower()
    user = (
        db.query(User)
        .filter((func.lower(User.email) == ident) | (User.mobile == ident))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        write_audit_log(db, action="login_failed", target=ident, request=request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/mobile or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    write_audit_log(db, action="user_login", target=user.email, details=f"role={user.role}", actor=user, request=request)
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=UserPublicOut.model_validate(user))


@router.post("/auth/logout")
def logout_user(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    write_audit_log(db, action="user_logout", target=current_user.email, actor=current_user, request=request)
    return {"message": "Logged out successfully."}


@router.get("/users/me", response_model=UserPublicOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/users/me", response_model=UserPublicOut)
def update_profile(
    payload: UserProfileUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.mobile:
        digits = "".join(ch for ch in payload.mobile if ch.isdigit())
        if len(digits) < 10:
            raise HTTPException(status_code=400, detail="Invalid mobile number.")
        conflict = db.query(User).filter(User.mobile == digits, User.id != current_user.id).first()
        if conflict:
            raise HTTPException(status_code=409, detail="Mobile number already in use.")
        current_user.mobile = digits
    db.commit()
    db.refresh(current_user)
    write_audit_log(db, action="profile_updated", target=current_user.email, actor=current_user, request=request)
    return current_user


@router.post("/auth/change-password")
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    write_audit_log(db, action="password_changed", target=current_user.email, actor=current_user, request=request)
    return {"message": "Password updated successfully."}
