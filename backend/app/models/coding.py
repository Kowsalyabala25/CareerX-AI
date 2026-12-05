from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CodingProblem(Base):
    """Topic-wise coding problem with multi-language starter templates and test cases."""

    __tablename__ = "coding_problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), index=True, nullable=False)  # beginner | intermediate | advanced
    topic: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    subtopic: Mapped[str] = mapped_column(String(80), default="Core Patterns", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_format: Mapped[str] = mapped_column(Text, nullable=False)
    output_format: Mapped[str] = mapped_column(Text, nullable=False)
    constraints: Mapped[str] = mapped_column(Text, nullable=False)
    hints: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    time_complexity: Mapped[str] = mapped_column(String(80), default="O(n)", nullable=False)
    space_complexity: Mapped[str] = mapped_column(String(80), default="O(1)", nullable=False)
    starter_code: Mapped[dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)
    test_cases: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=40, nullable=False)

    submissions: Mapped[list["CodingSubmission"]] = relationship(
        back_populates="problem",
        cascade="all, delete-orphan",
    )


class CodingSubmission(Base):
    """Persisted code submission and real test-case evaluation record."""

    __tablename__ = "coding_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    problem_id: Mapped[int] = mapped_column(
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(20), nullable=False)  # python | java | c | cpp
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)  # accepted | wrong_answer | compilation_error | runtime_error | time_limit
    passed_tests: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tests: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    runtime_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    test_results: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    is_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    execution_engine: Mapped[str] = mapped_column(String(40), default="wandbox", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    problem: Mapped["CodingProblem"] = relationship(back_populates="submissions")
