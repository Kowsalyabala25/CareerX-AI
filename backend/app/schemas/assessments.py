from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


DifficultyFilter = Literal["all", "beginner", "intermediate", "advanced"]


class TopicCatalogItem(BaseModel):
    category: str
    topic: str
    subtopics: list[str]
    total_questions: int
    beginner_count: int
    intermediate_count: int
    advanced_count: int
    attempts_count: int = 0
    best_score: float | None = None


class AssessmentCatalogResponse(BaseModel):
    total_questions: int
    category_counts: dict[str, int]
    topics: list[TopicCatalogItem]


class TopicAssessmentStartRequest(BaseModel):
    category: Literal["Java", "DSA", "Aptitude"]
    topic: str = Field(..., min_length=2, max_length=80)
    difficulty: DifficultyFilter = "all"
    question_count: int = Field(default=10, ge=3, le=30)
    duration_minutes: int = Field(default=10, ge=1, le=90)


class AssessmentQuestionPublic(BaseModel):
    item_id: int
    question_id: int
    order_index: int
    topic: str
    subtopic: str
    difficulty: str
    prompt: str
    code_snippet: str
    options: list[str]
    selected_option_index: int | None = None
    marked_for_review: bool = False


class TopicAssessmentSessionOut(BaseModel):
    id: int
    category: str
    topic: str
    assessment_type: str = "topic"
    week_key: str = ""
    difficulty: str
    duration_minutes: int
    question_count: int
    status: str
    created_at: datetime
    questions: list[AssessmentQuestionPublic]


class AssessmentProgressUpdate(BaseModel):
    item_id: int
    selected_option_index: int | None = None
    marked_for_review: bool | None = None


class AssessmentSubmitAnswer(BaseModel):
    item_id: int
    selected_option_index: int | None = None
    marked_for_review: bool = False


class TopicAssessmentSubmitRequest(BaseModel):
    answers: list[AssessmentSubmitAnswer] = []
    time_taken_seconds: int = Field(default=0, ge=0, le=7200)
    timed_out: bool = False


class AssessmentReviewItem(BaseModel):
    item_id: int
    order_index: int
    topic: str
    subtopic: str
    difficulty: str
    prompt: str
    code_snippet: str
    options: list[str]
    selected_option_index: int | None
    correct_option_index: int
    is_correct: bool
    marked_for_review: bool
    explanation: str


class TopicAssessmentResultOut(BaseModel):
    id: int
    category: str
    topic: str
    assessment_type: str = "topic"
    week_key: str = ""
    difficulty: str
    duration_minutes: int
    question_count: int
    score_percent: float
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    time_taken_seconds: int
    timed_out: bool
    xp_earned: int
    created_at: datetime
    completed_at: datetime | None = None
    newly_unlocked_badges: list[str] = []
    review: list[AssessmentReviewItem] = []


class TopicAssessmentHistoryItem(BaseModel):
    id: int
    category: str
    topic: str
    assessment_type: str = "topic"
    week_key: str = ""
    difficulty: str
    question_count: int
    score_percent: float
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    time_taken_seconds: int
    timed_out: bool
    xp_earned: int
    created_at: datetime


class WeeklyTestStartRequest(BaseModel):
    category: Literal["Java", "DSA", "Aptitude"]
    question_count: int = Field(default=15, ge=15, le=20)


class WeeklyTestCardSchema(BaseModel):
    category: str
    title: str
    question_count: int
    duration_minutes: int
    xp_reward: int
    description: str
    completed: bool
    attempts_count: int
    best_score: float | None = None
    latest_score: float | None = None
    latest_attempt_id: int | None = None
    xp_already_claimed: bool = False


class WeeklyAssessmentCatalogOut(BaseModel):
    week_key: str
    week_label: str
    completed_count: int
    total_count: int
    tests: list[WeeklyTestCardSchema] = []
