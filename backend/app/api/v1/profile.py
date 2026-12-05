from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import StudentProfile, User
from app.schemas.profile import ProfileOut, ProfileUpdate
from app.services.onboarding import seed_student_workspace

router = APIRouter(prefix="/profile", tags=["Profile & Settings"])


@router.get("", response_model=ProfileOut)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = seed_student_workspace(db, current_user)
        db.commit()
        db.refresh(profile)

    return ProfileOut(
        email=current_user.email,
        full_name=current_user.full_name,
        college=profile.college,
        degree=profile.degree,
        branch=profile.branch,
        graduation_year=profile.graduation_year,
        target_role=profile.target_role,
        target_companies=profile.target_companies,
        preferred_language=profile.preferred_language,
        daily_study_goal_minutes=profile.daily_study_goal_minutes,
        theme_preference=profile.theme_preference,
        streak_days=profile.streak_days,
        overall_readiness_score=round(profile.overall_readiness_score, 1),
    )


@router.patch("", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = seed_student_workspace(db, current_user)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    updatable_fields = (
        "college",
        "degree",
        "branch",
        "graduation_year",
        "target_role",
        "target_companies",
        "preferred_language",
        "daily_study_goal_minutes",
        "theme_preference",
    )
    for field in updatable_fields:
        value = getattr(payload, field)
        if value is not None:
            setattr(profile, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(profile)
    db.refresh(current_user)

    return ProfileOut(
        email=current_user.email,
        full_name=current_user.full_name,
        college=profile.college,
        degree=profile.degree,
        branch=profile.branch,
        graduation_year=profile.graduation_year,
        target_role=profile.target_role,
        target_companies=profile.target_companies,
        preferred_language=profile.preferred_language,
        daily_study_goal_minutes=profile.daily_study_goal_minutes,
        theme_preference=profile.theme_preference,
        streak_days=profile.streak_days,
        overall_readiness_score=round(profile.overall_readiness_score, 1),
    )
