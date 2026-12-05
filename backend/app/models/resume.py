from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ResumeDocument(Base):
    """Structured student resume persisted for editing, templates, and PDF export."""

    __tablename__ = "resume_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    template_id: Mapped[str] = mapped_column(
        String(40), default="modern_clean", nullable=False
    )  # modern_clean | classic_ats | executive_minimal
    full_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    linkedin_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    github_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    portfolio_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    headline: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    education: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    projects: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    internships: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    certifications: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    achievements: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ATSAnalysisReport(Base):
    """Transparent ATS compatibility analysis record from uploaded PDF/DOCX."""

    __tablename__ = "ats_analysis_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    target_role: Mapped[str] = mapped_column(String(140), default="", nullable=False)
    estimated_score: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    section_completeness_score: Mapped[float] = mapped_column(Float, nullable=False)
    impact_metrics_score: Mapped[float] = mapped_column(Float, nullable=False)
    matched_keywords: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_keywords: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    skill_gaps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    section_feedback: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    extracted_char_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ai_feedback_used: Mapped[str] = mapped_column(String(80), default="deterministic", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
