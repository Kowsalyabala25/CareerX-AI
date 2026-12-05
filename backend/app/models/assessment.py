from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class QuestionBankItem(Base):
    """Structured question bank item across Java, DSA, and Aptitude topics."""

    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    uid: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # Java | DSA | Aptitude
    topic: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    subtopic: Mapped[str] = mapped_column(String(80), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), index=True, nullable=False)  # beginner | intermediate | advanced
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    code_snippet: Mapped[str] = mapped_column(Text, default="", nullable=False)
    options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    mistake_tag: Mapped[str] = mapped_column(String(80), default="Conceptual Gap", nullable=False)


class TopicAssessmentAttempt(Base):
    """Individual topic-wise configurable timed assessment attempt."""

    __tablename__ = "topic_assessment_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    topic: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    assessment_type: Mapped[str] = mapped_column(
        String(30), default="topic", index=True, nullable=False
    )  # topic | weekly | aptitude_speed | weak_topic
    week_key: Mapped[str] = mapped_column(String(20), default="", index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="all", nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    timed_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="in_progress", nullable=False)  # in_progress | completed
    score_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incorrect_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unanswered_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    items: Mapped[list["TopicAssessmentItem"]] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
        order_by="TopicAssessmentItem.order_index",
    )


class TopicAssessmentItem(Base):
    """Individual question slot in a topic-wise assessment attempt."""

    __tablename__ = "topic_assessment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("topic_assessment_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("question_bank.id", ondelete="CASCADE"),
        nullable=False,
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    selected_option_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    marked_for_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    attempt: Mapped["TopicAssessmentAttempt"] = relationship(back_populates="items")
    question: Mapped["QuestionBankItem"] = relationship()
