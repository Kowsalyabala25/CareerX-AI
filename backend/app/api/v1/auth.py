from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import PasswordResetToken, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordConfirmRequest,
    ResetPasswordConfirmResponse,
    ResetPasswordValidateResponse,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserPublic,
)
from app.services.email_service import send_password_reset_email
from app.services.onboarding import seed_student_workspace

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        masked_local = local[0] + "*" if local else "*"
    else:
        masked_local = local[:2] + "*" * max(2, len(local) - 2)
    return f"{masked_local}@{domain}"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_student(payload: UserCreate, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new student account and provision initial placement readiness data."""
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    seed_student_workspace(
        db,
        user,
        college=payload.college.strip(),
        branch=payload.branch.strip() or "Computer Science",
        graduation_year=payload.graduation_year,
        target_role=payload.target_role.strip() or "Software Development Engineer",
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserPublic.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login_student(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate an existing student with email and password."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserPublic.model_validate(user))


@router.get("/me", response_model=UserPublic)
def get_authenticated_user(current_user: User = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated student."""
    return UserPublic.model_validate(current_user)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def request_password_reset(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    """Issue a single-use expiring password reset link via SMTP or development preview."""
    settings = get_settings()
    expire_mins = settings.password_reset_expire_minutes
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()

    safe_message = (
        "If an active CareerX AI account matches this email, a password reset link has been issued."
    )
    if not user or not user.is_active:
        return ForgotPasswordResponse(
            message=safe_message,
            delivery_mode="none",
            expires_in_minutes=expire_mins,
            dev_reset_link=None,
        )

    # Invalidate prior unused reset tokens for this account
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.is_used.is_(False),
    ).update({"is_used": True, "used_at": datetime.now(timezone.utc)})

    raw_token = secrets.token_urlsafe(32)
    token_row = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_reset_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=expire_mins),
        is_used=False,
    )
    db.add(token_row)
    db.commit()

    reset_link = f"{settings.frontend_base_url.rstrip('/')}/reset-password?token={raw_token}"
    sent_via_smtp = send_password_reset_email(user.email, user.full_name, reset_link, expire_mins)
    if sent_via_smtp:
        return ForgotPasswordResponse(
            message=safe_message,
            delivery_mode="smtp",
            expires_in_minutes=expire_mins,
            dev_reset_link=None,
        )

    if settings.environment == "development":
        return ForgotPasswordResponse(
            message="Development mode: SMTP is not configured, so your secure reset link is shown below.",
            delivery_mode="dev_preview",
            expires_in_minutes=expire_mins,
            dev_reset_link=reset_link,
        )

    return ForgotPasswordResponse(
        message=safe_message,
        delivery_mode="none",
        expires_in_minutes=expire_mins,
        dev_reset_link=None,
    )


@router.get("/reset-password/validate", response_model=ResetPasswordValidateResponse)
def validate_reset_token(
    token: str = Query(..., min_length=16, max_length=256),
    db: Session = Depends(get_db),
) -> ResetPasswordValidateResponse:
    """Validate whether a password reset token is active, unused, and unexpired."""
    row = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == _hash_reset_token(token.strip()))
        .first()
    )
    if not row or row.is_used or _as_utc(row.expires_at) <= datetime.now(timezone.utc):
        return ResetPasswordValidateResponse(
            valid=False,
            email_hint=None,
            message="This password reset link is invalid or has expired.",
        )

    user = db.query(User).filter(User.id == row.user_id, User.is_active.is_(True)).first()
    if not user:
        return ResetPasswordValidateResponse(
            valid=False,
            email_hint=None,
            message="Associated account is inactive or unavailable.",
        )

    return ResetPasswordValidateResponse(
        valid=True,
        email_hint=_mask_email(user.email),
        message="Verified reset token.",
    )


@router.post("/reset-password", response_model=ResetPasswordConfirmResponse)
def confirm_password_reset(
    payload: ResetPasswordConfirmRequest,
    db: Session = Depends(get_db),
) -> ResetPasswordConfirmResponse:
    """Verify single-use reset token and update student's bcrypt password hash."""
    row = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == _hash_reset_token(payload.token.strip()))
        .first()
    )
    if not row or row.is_used or _as_utc(row.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or has expired. Please request a new one.",
        )

    user = db.query(User).filter(User.id == row.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found or inactive.",
        )

    user.hashed_password = hash_password(payload.new_password)
    row.is_used = True
    row.used_at = datetime.now(timezone.utc)
    db.commit()

    return ResetPasswordConfirmResponse(
        message="Password reset successful. You can now sign in with your new password."
    )
