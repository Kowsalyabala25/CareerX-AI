from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GamifiedChallenge(Base):
    """Interactive daily challenge, debugging game, find-the-output, or identify-the-error challenge."""

    __tablename__ = "gamified_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    challenge_type: Mapped[str] = mapped_column(
        String(40), index=True, nullable=False
    )  # daily_coding | debugging | find_output | identify_error
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="intermediate", nullable=False)
    topic: Mapped[str] = mapped_column(String(80), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    code_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    # For find_output / identify_error: multiple-choice or exact expected answer
    options: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    correct_option_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_text_answer: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    # For daily_coding / debugging: real sandbox test cases
    test_cases: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    is_daily_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ChallengeAttempt(Base):
    """Persisted gamified challenge evaluation attempt."""

    __tablename__ = "challenge_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    challenge_id: Mapped[int] = mapped_column(
        ForeignKey("gamified_challenges.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    submitted_answer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class Badge(Base):
    """Achievement badge definition."""

    __tablename__ = "badges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    icon_name: Mapped[str] = mapped_column(String(40), default="award", nullable=False)
    xp_bonus: Mapped[int] = mapped_column(Integer, default=50, nullable=False)


class UserBadge(Base):
    """Earned achievement badge per student."""

    __tablename__ = "user_badges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    badge_id: Mapped[int] = mapped_column(
        ForeignKey("badges.id", ondelete="CASCADE"),
        nullable=False,
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class XPTransaction(Base):
    """Immutable XP award ledger entry with per-user unique reference_key to prevent duplicate rewards."""

    __tablename__ = "xp_transactions"
    __table_args__ = (UniqueConstraint("user_id", "reference_key", name="uq_xp_user_ref"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    reference_key: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class DailyActivityLog(Base):
    """Tracks actual calendar days with at least one completed eligible learning activity."""

    __tablename__ = "daily_activity_logs"
    __table_args__ = (UniqueConstraint("user_id", "activity_date", name="uq_activity_user_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    activity_date: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    activities_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
