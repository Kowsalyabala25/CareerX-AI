from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class DailyTaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: Literal["coding", "aptitude", "resume", "interview", "learning"] = "coding"
    priority: Literal["high", "medium", "low"] = "medium"
    estimated_minutes: int = Field(default=25, ge=5, le=240)
    route_path: str = Field(default="/coding", max_length=100)


class DailyTaskUpdate(BaseModel):
    is_completed: bool | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    priority: Literal["high", "medium", "low"] | None = None


class DailyTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    priority: str
    estimated_minutes: int
    is_completed: bool
    route_path: str
    created_at: datetime


class LearningModuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    domain: str
    completed_units: int
    total_units: int
    progress_percent: float
    route_path: str
    status: str


class WeakTopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    domain: str
    mastery_percent: float
    accuracy_percent: float
    impact_level: str
    recommended_action: str
    route_path: str


class RecommendedActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: str
    estimated_minutes: int
    xp_reward: int
    priority_rank: int
    route_path: str


class PerformancePointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    coding_score: float
    aptitude_score: float
    readiness_score: float
    problems_solved: int


class CodingPerformanceSummary(BaseModel):
    score: float
    easy_solved: int
    medium_solved: int
    hard_solved: int
    total_solved: int
    attempted_count: int = 0
    failed_count: int = 0
    total_submissions: int = 0
    total_problems_available: int = 0
    preferred_language: str


class XPTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_type: str
    description: str
    amount: int
    created_at: datetime


class XPRuleOut(BaseModel):
    activity: str
    xp: str
    rule: str


class LevelTierOut(BaseModel):
    level: int
    name: str
    min_xp: int
    max_xp: int | None = None


class XPSummaryOut(BaseModel):
    xp_points: int
    level_number: int
    level_name: str
    next_level_name: str | None = None
    xp_for_current_level: int
    xp_for_next_level: int | None = None
    xp_to_next_level: int
    progress_percent: float
    recent_history: list[XPTransactionOut] = []
    how_to_earn: list[XPRuleOut] = []
    levels: list[LevelTierOut] = []


class WeeklyCalendarDayOut(BaseModel):
    date: str
    day_label: str
    completed: bool
    activities_count: int
    xp_earned: int
    is_today: bool


class StreakSummaryOut(BaseModel):
    current_streak: int
    longest_streak: int
    streak_active_today: bool
    weekly_calendar: list[WeeklyCalendarDayOut] = []


class DailyGameCardOut(BaseModel):
    game_type: str
    title: str
    subtitle: str
    description: str
    xp_reward: int
    completed_today: bool
    challenge_slug: str | None = None
    target_topic: str
    route_path: str


class WeeklyTestCardOut(BaseModel):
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


class WeeklyTestProgressOut(BaseModel):
    week_key: str
    week_label: str
    completed_count: int
    total_count: int
    tests: list[WeeklyTestCardOut] = []


class DashboardBadgeOut(BaseModel):
    code: str
    name: str
    description: str
    icon_name: str
    xp_bonus: int
    earned: bool
    earned_at: datetime | None = None


class TopicStrengthOut(BaseModel):
    topic: str
    domain: str
    accuracy_percent: float
    attempts_count: int
    route_path: str


class AptitudePerformanceSummary(BaseModel):
    score: float
    accuracy: float
    tests_taken: int
    quant_percent: float
    logical_percent: float
    verbal_percent: float


class ReadinessBreakdown(BaseModel):
    overall_score: float
    coding_score: float
    aptitude_score: float
    interview_score: float
    resume_score: float
    streak_days: int
    target_role: str
    readiness_band: str


class DashboardSummaryResponse(BaseModel):
    student_name: str
    readiness: ReadinessBreakdown
    coding_performance: CodingPerformanceSummary
    aptitude_performance: AptitudePerformanceSummary
    daily_tasks: list[DailyTaskOut]
    learning_progress: list[LearningModuleOut]
    weak_topics: list[WeakTopicOut]
    strong_topics: list[TopicStrengthOut] = []
    recommended_activities: list[RecommendedActivityOut]
    performance_trend: list[PerformancePointOut]
    xp_summary: XPSummaryOut
    streak_summary: StreakSummaryOut
    todays_challenges: list[DailyGameCardOut] = []
    weekly_tests: WeeklyTestProgressOut
    badges: list[DashboardBadgeOut] = []
