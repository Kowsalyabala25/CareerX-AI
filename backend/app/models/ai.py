from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MentorSession(Base):
    """Persisted AI Career Mentor conversation session."""

    __tablename__ = "mentor_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), default="Career Mentor Session", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    messages: Mapped[list["MentorMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="MentorMessage.id",
    )


class MentorMessage(Base):
    """Individual user or assistant turn in an AI Career Mentor session."""

    __tablename__ = "mentor_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("mentor_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    model_used: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    session: Mapped["MentorSession"] = relationship(back_populates="messages")


class AISkillRoadmap(Base):
    """Persisted AI Skill Gap Analysis & Personalized Learning Roadmap."""

    __tablename__ = "ai_skill_roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    weak_topics_analysis: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    improvement_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    roadmap_phases: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    model_used: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class InterviewSession(Base):
    """AI Mock Interview session with dynamic turns and performance report."""

    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    interview_type: Mapped[str] = mapped_column(
        String(40), nullable=False
    )  # technical | hr | java | python | aptitude
    difficulty: Mapped[str] = mapped_column(String(30), default="intermediate", nullable=False)
    target_role: Mapped[str] = mapped_column(String(120), nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="in_progress", nullable=False)  # in_progress | completed
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    technical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    model_used: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    turns: Mapped[list["InterviewTurn"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewTurn.turn_number",
    )


class InterviewTurn(Base):
    """Single dynamic question + student answer + AI evaluation in a mock interview."""

    __tablename__ = "interview_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    focus_topic: Mapped[str] = mapped_column(String(100), default="Core Concepts", nullable=False)
    student_answer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    technical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    technical_feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    communication_feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    ideal_answer_points: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_answered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    session: Mapped["InterviewSession"] = relationship(back_populates="turns")


class ProjectRecommendation(Base):
    """Persisted AI project recommendation with roadmap and verified GitHub reference."""

    __tablename__ = "project_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    technologies: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    features: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False)
    development_roadmap: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    github_repo_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    github_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    github_stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    github_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    skills_input: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    interests_input: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(40), default="intermediate", nullable=False)
    career_goal: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
