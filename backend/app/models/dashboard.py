from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DailyTask(Base):
    """Actionable daily placement preparation task."""

    __tablename__ = "daily_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="coding", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    route_path: Mapped[str] = mapped_column(String(100), default="/coding", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="daily_tasks")


class LearningModule(Base):
    """Learning track progress per student."""

    __tablename__ = "learning_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    domain: Mapped[str] = mapped_column(String(60), nullable=False)
    completed_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_units: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    route_path: Mapped[str] = mapped_column(String(100), default="/skills", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="in_progress", nullable=False)

    user: Mapped["User"] = relationship(back_populates="learning_modules")


class WeakTopic(Base):
    """Identified skill or topic gap requiring focused practice."""

    __tablename__ = "weak_topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    domain: Mapped[str] = mapped_column(String(60), nullable=False)
    mastery_percent: Mapped[float] = mapped_column(Float, default=40.0, nullable=False)
    accuracy_percent: Mapped[float] = mapped_column(Float, default=45.0, nullable=False)
    impact_level: Mapped[str] = mapped_column(String(20), default="moderate", nullable=False)
    recommended_action: Mapped[str] = mapped_column(String(200), nullable=False)
    route_path: Mapped[str] = mapped_column(String(100), default="/coding", nullable=False)

    user: Mapped["User"] = relationship(back_populates="weak_topics")


class RecommendedActivity(Base):
    """AI-prioritized next best placement activity."""

    __tablename__ = "recommended_activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    priority_rank: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    route_path: Mapped[str] = mapped_column(String(100), default="/mentor", nullable=False)

    user: Mapped["User"] = relationship(back_populates="recommended_activities")


class PerformancePoint(Base):
    """Time-series performance point for dashboard charts."""

    __tablename__ = "performance_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    label: Mapped[str] = mapped_column(String(20), nullable=False)
    coding_score: Mapped[float] = mapped_column(Float, nullable=False)
    aptitude_score: Mapped[float] = mapped_column(Float, nullable=False)
    readiness_score: Mapped[float] = mapped_column(Float, nullable=False)
    problems_solved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="performance_points")
