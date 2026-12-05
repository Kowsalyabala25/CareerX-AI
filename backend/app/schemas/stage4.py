from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


TemplateId = Literal["modern_clean", "classic_ats", "executive_minimal"]


class EducationEntry(BaseModel):
    institution: str = ""
    degree: str = ""
    year: str = ""
    grade: str = ""


class ProjectEntry(BaseModel):
    title: str = ""
    tech_stack: str = ""
    description: str = ""
    highlights: list[str] = []


class InternshipEntry(BaseModel):
    company: str = ""
    role: str = ""
    duration: str = ""
    highlights: list[str] = []


class ResumeDocumentPayload(BaseModel):
    template_id: TemplateId = "modern_clean"
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    phone: str = Field(default="", max_length=40)
    location: str = Field(default="", max_length=120)
    linkedin_url: str = Field(default="", max_length=255)
    github_url: str = Field(default="", max_length=255)
    portfolio_url: str = Field(default="", max_length=255)
    headline: str = Field(default="", max_length=180)
    summary: str = Field(default="", max_length=3000)
    education: list[EducationEntry] = []
    skills: list[str] = []
    projects: list[ProjectEntry] = []
    internships: list[InternshipEntry] = []
    certifications: list[str] = []
    achievements: list[str] = []


class ResumeDocumentOut(ResumeDocumentPayload):
    model_config = ConfigDict(from_attributes=True)

    id: int
    updated_at: datetime


class ResumeSummaryGenRequest(BaseModel):
    target_role: str = Field(default="", max_length=120)
    skills: list[str] = []
    highlights: str = Field(default="", max_length=1500)


class ResumeSummaryGenOut(BaseModel):
    summary: str
    model_used: str


# ---------------- ATS Analyzer ----------------


class ATSSectionFeedbackItem(BaseModel):
    section: str
    status: str
    feedback: str


class ATSAnalysisReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    target_role: str
    estimated_score: float
    keyword_match_score: float
    section_completeness_score: float
    impact_metrics_score: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    skill_gaps: list[str]
    section_feedback: list[ATSSectionFeedbackItem]
    extracted_char_count: int
    ai_feedback_used: str
    created_at: datetime


# ---------------- Full Performance Analytics ----------------


class DailyActivitySummary(BaseModel):
    tasks_completed: int
    tasks_total: int
    coding_submissions: int
    quiz_attempts: int
    challenges_completed: int
    interviews_completed: int
    streak_days: int
    xp_points: int


class InterviewScorePoint(BaseModel):
    id: int
    interview_type: str
    overall_score: float
    technical_score: float
    communication_score: float
    created_at: datetime


class QuizPerformanceBar(BaseModel):
    category: str
    avg_score: float
    attempts: int


class FullAnalyticsOut(BaseModel):
    placement_readiness: dict
    question_stats: dict
    coding_stats: dict
    quiz_performance: list[QuizPerformanceBar]
    assessment_scores: list[dict]
    topic_wise_accuracy: list[dict]
    strongest_topics: list[dict]
    weakest_topics: list[dict]
    learning_progress: list[dict]
    interview_scores: list[InterviewScorePoint]
    daily_activity: DailyActivitySummary
    skill_improvement: list[dict]
    readiness_trend: list[dict]


# ---------------- Admin Dashboard ----------------


class AdminPlatformAnalyticsOut(BaseModel):
    total_students: int
    active_students: int
    total_coding_questions: int
    total_coding_submissions: int
    accepted_submissions: int
    total_quizzes: int
    total_quiz_attempts: int
    total_gamified_challenges: int
    total_mock_interviews: int
    total_ats_scans: int
    avg_readiness_score: float


class AdminStudentOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    college: str
    target_role: str
    overall_readiness_score: float
    xp_points: int
    streak_days: int
    created_at: datetime


class AdminStudentUpdate(BaseModel):
    is_active: bool | None = None
    role: Literal["student", "admin"] | None = None


class AdminCodingQuestionCreate(BaseModel):
    slug: str = Field(..., min_length=3, max_length=120)
    title: str = Field(..., min_length=3, max_length=180)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    topic: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=10)
    input_format: str = Field(default="Standard input")
    output_format: str = Field(default="Standard output")
    constraints: str = Field(default="1 <= n <= 10^5")
    xp_reward: int = Field(default=50, ge=10, le=500)
    sample_input: str = Field(..., min_length=1)
    sample_expected: str = Field(..., min_length=1)


class AdminQuizQuestionCreate(BaseModel):
    prompt: str = Field(..., min_length=5)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_option_index: int = Field(..., ge=0, le=5)
    explanation: str = Field(..., min_length=5)
    topic: str = Field(default="General")


class AdminQuizCreate(BaseModel):
    slug: str = Field(..., min_length=3, max_length=120)
    title: str = Field(..., min_length=3, max_length=180)
    category: Literal["programming", "aptitude", "technical"] = "technical"
    topic: str = Field(..., min_length=2, max_length=80)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    duration_minutes: int = Field(default=10, ge=1, le=120)
    description: str = Field(..., min_length=5)
    xp_reward: int = Field(default=50, ge=10, le=500)
    questions: list[AdminQuizQuestionCreate] = Field(..., min_length=1)


class AdminChallengeCreate(BaseModel):
    slug: str = Field(..., min_length=3, max_length=120)
    title: str = Field(..., min_length=3, max_length=180)
    challenge_type: Literal["daily_coding", "debugging", "find_output", "identify_error"] = "find_output"
    language: Literal["python", "java", "c", "cpp"] = "python"
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    topic: str = Field(..., min_length=2, max_length=80)
    prompt: str = Field(..., min_length=5)
    code_snippet: str = Field(..., min_length=3)
    options: list[str] = []
    correct_option_index: int | None = None
    explanation: str = Field(..., min_length=5)
    xp_reward: int = Field(default=50, ge=10, le=500)
