from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    """Registered student account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="student", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    profile: Mapped["StudentProfile"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    daily_tasks: Mapped[list["DailyTask"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    learning_modules: Mapped[list["LearningModule"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    weak_topics: Mapped[list["WeakTopic"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    recommended_activities: Mapped[list["RecommendedActivity"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    performance_points: Mapped[list["PerformancePoint"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class StudentProfile(Base):
    """Student placement target, academic info, and readiness metrics."""

    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    college: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    degree: Mapped[str] = mapped_column(String(120), default="B.Tech / B.E.", nullable=False)
    branch: Mapped[str] = mapped_column(String(120), default="Computer Science", nullable=False)
    graduation_year: Mapped[int] = mapped_column(Integer, default=2027, nullable=False)
    target_role: Mapped[str] = mapped_column(
        String(120),
        default="Software Development Engineer",
        nullable=False,
    )
    target_companies: Mapped[str] = mapped_column(
        Text,
        default="Product Startups, Tier-1 Tech",
        nullable=False,
    )
    preferred_language: Mapped[str] = mapped_column(String(40), default="Python", nullable=False)
    daily_study_goal_minutes: Mapped[int] = mapped_column(Integer, default=90, nullable=False)
    theme_preference: Mapped[str] = mapped_column(String(20), default="dark", nullable=False)

    streak_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    xp_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_active_date: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    overall_readiness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    previous_readiness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    coding_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    previous_coding_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    aptitude_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    previous_aptitude_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    interview_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    resume_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    coding_easy_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coding_medium_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coding_hard_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    aptitude_accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    aptitude_tests_taken: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")


class PasswordResetToken(Base):
    """Single-use, expiring password reset token stored securely as a SHA-256 hash."""

    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
