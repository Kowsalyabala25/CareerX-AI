from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


LanguageCode = Literal["python", "java", "c", "cpp"]


class VisibleTestCase(BaseModel):
    input: str
    expected: str


class CodingProblemSummary(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    topic: str
    subtopic: str = "Core Patterns"
    xp_reward: int
    solved: bool
    best_accuracy: float | None = None
    attempts_count: int = 0


class CodingProblemDetail(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    topic: str
    subtopic: str = "Core Patterns"
    description: str
    input_format: str
    output_format: str
    constraints: str
    hints: list[str]
    explanation: str
    time_complexity: str
    space_complexity: str
    starter_code: dict[str, str]
    sample_test_cases: list[VisibleTestCase]
    total_test_cases: int
    xp_reward: int
    solved: bool


class CodeRunRequest(BaseModel):
    language: LanguageCode
    source_code: str = Field(..., min_length=1, max_length=50000)
    custom_stdin: str | None = None


class CodeSubmitRequest(BaseModel):
    language: LanguageCode
    source_code: str = Field(..., min_length=1, max_length=50000)
    time_taken_seconds: int = Field(default=0, ge=0, le=86400)


class TestCaseResultOut(BaseModel):
    case_number: int
    is_hidden: bool
    passed: bool
    status: str
    runtime_ms: int
    input: str | None = None
    expected_output: str | None = None
    actual_output: str | None = None
    error: str = ""


class CodeRunResponse(BaseModel):
    status: str
    engine: str
    runtime_ms: int
    stdout: str = ""
    stderr: str = ""
    compile_output: str = ""
    results: list[TestCaseResultOut] = []


class CodingSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    problem_id: int
    problem_slug: str = ""
    problem_title: str = ""
    language: str
    status: str
    passed_tests: int
    total_tests: int
    accuracy_percent: float
    runtime_ms: int
    time_taken_seconds: int
    error_message: str
    is_accepted: bool
    execution_engine: str
    created_at: datetime
    test_results: list[TestCaseResultOut] = []
    source_code: str = ""
    newly_unlocked_badges: list[str] = []


# ---------------- Quiz Schemas ----------------


class QuizSummaryOut(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    topic: str
    difficulty: str
    duration_minutes: int
    description: str
    xp_reward: int
    question_count: int
    attempts_count: int
    best_score: float | None = None


class QuizQuestionPublic(BaseModel):
    id: int
    prompt: str
    code_snippet: str
    options: list[str]
    topic: str


class QuizDetailOut(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    topic: str
    difficulty: str
    duration_minutes: int
    description: str
    xp_reward: int
    questions: list[QuizQuestionPublic]


class QuizAnswerItem(BaseModel):
    question_id: int
    selected_option_index: int | None = None


class QuizSubmitRequest(BaseModel):
    answers: list[QuizAnswerItem]
    time_taken_seconds: int = Field(default=0, ge=0, le=7200)
    timed_out: bool = False


class QuizQuestionReview(BaseModel):
    question_id: int
    prompt: str
    code_snippet: str
    options: list[str]
    selected_option_index: int | None
    correct_option_index: int
    is_correct: bool
    explanation: str
    topic: str


class QuizAttemptResultOut(BaseModel):
    id: int
    quiz_slug: str
    quiz_title: str
    category: str
    score_percent: float
    correct_count: int
    total_questions: int
    time_taken_seconds: int
    timed_out: bool
    xp_earned: int
    created_at: datetime
    newly_unlocked_badges: list[str] = []
    review: list[QuizQuestionReview] = []


class QuizAttemptSummaryOut(BaseModel):
    id: int
    quiz_slug: str
    quiz_title: str
    category: str
    score_percent: float
    correct_count: int
    total_questions: int
    time_taken_seconds: int
    timed_out: bool
    xp_earned: int
    created_at: datetime


# ---------------- Gamification Schemas ----------------


class GamifiedChallengeOut(BaseModel):
    id: int
    slug: str
    title: str
    challenge_type: str
    language: str
    difficulty: str
    topic: str
    prompt: str
    code_snippet: str
    options: list[str]
    xp_reward: int
    is_daily_featured: bool
    completed: bool = False


class ChallengeSubmitRequest(BaseModel):
    selected_option_index: int | None = None
    source_code: str | None = None
    text_answer: str | None = None
    time_taken_seconds: int = Field(default=0, ge=0, le=7200)


class ChallengeSubmitResultOut(BaseModel):
    challenge_slug: str
    is_correct: bool
    xp_earned: int
    feedback: str
    explanation: str
    test_results: list[TestCaseResultOut] = []
    newly_unlocked_badges: list[str] = []
    current_xp: int
    streak_days: int


class BadgeOut(BaseModel):
    code: str
    name: str
    description: str
    icon_name: str
    xp_bonus: int
    earned: bool
    earned_at: datetime | None = None


class LeaderboardEntryOut(BaseModel):
    rank: int
    full_name: str
    college: str
    xp_points: int
    streak_days: int
    overall_readiness_score: float
    is_current_user: bool


class GamificationOverviewOut(BaseModel):
    xp_points: int
    streak_days: int
    longest_streak: int = 0
    streak_active_today: bool = False
    challenges_completed: int
    badges: list[BadgeOut]
    leaderboard: list[LeaderboardEntryOut]
    challenges: list[GamifiedChallengeOut]
    weekly_calendar: list[dict] = []
    level_info: dict | None = None
    xp_history: list[dict] = []
    xp_rules: list[dict] = []
    daily_games: list[dict] = []


class DailyQuickGameStartRequest(BaseModel):
    game_type: Literal["aptitude_speed", "weak_topic"]


# ---------------- Personalized Learning Schemas ----------------


class TopicPerformanceItem(BaseModel):
    topic: str
    domain: str
    accuracy_percent: float
    attempts_count: int
    status: str  # strong | improving | weak


class MistakePatternOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    domain: str
    mistake_pattern: str
    occurrence_count: int
    last_occurred_at: datetime


class RecommendedExerciseOut(BaseModel):
    title: str
    exercise_type: str  # coding | quiz | challenge
    topic: str
    difficulty: str
    reason: str
    route_path: str
    slug: str


class PerformanceDeltaOut(BaseModel):
    metric: str
    previous_value: float
    current_value: float
    delta: float


class PersonalizedInsightsOut(BaseModel):
    coding_accuracy_avg: float
    coding_avg_time_seconds: int
    quiz_accuracy_avg: float
    total_coding_submissions: int
    total_quiz_attempts: int
    topic_breakdown: list[TopicPerformanceItem]
    repeated_mistakes: list[MistakePatternOut]
    recommended_exercises: list[RecommendedExerciseOut]
    performance_comparison: list[PerformanceDeltaOut]
