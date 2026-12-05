from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class LLMStatusOut(BaseModel):
    configured: bool
    provider: str
    model: str
    message: str


# ---------------- AI Career Mentor ----------------


class MentorSessionCreate(BaseModel):
    title: str = Field(default="Career Mentor Session", min_length=1, max_length=180)


class MentorMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=6000)


class MentorMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    model_used: str
    created_at: datetime


class MentorSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MentorMessageOut] = []


class MentorReplyOut(BaseModel):
    session_id: int
    user_message: MentorMessageOut
    assistant_message: MentorMessageOut


# ---------------- AI Skill Gap & Roadmap ----------------


class WeakTopicAnalysisItem(BaseModel):
    topic: str
    root_cause: str
    priority: str
    target_accuracy: str


class RoadmapPhaseItem(BaseModel):
    phase: str
    duration: str
    focus_topics: list[str]
    milestones: list[str]
    recommended_practice: str


class AISkillRoadmapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    executive_summary: str
    weak_topics_analysis: list[WeakTopicAnalysisItem]
    improvement_areas: list[str]
    roadmap_phases: list[RoadmapPhaseItem]
    model_used: str
    created_at: datetime


# ---------------- AI Mock Interview ----------------


InterviewType = Literal["technical", "hr", "java", "python", "aptitude"]
InterviewDifficulty = Literal["beginner", "intermediate", "advanced"]


class InterviewStartRequest(BaseModel):
    interview_type: InterviewType = "technical"
    difficulty: InterviewDifficulty = "intermediate"
    target_role: str = Field(default="", max_length=120)
    total_questions: int = Field(default=4, ge=2, le=8)


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=2, max_length=8000)


class InterviewTurnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    turn_number: int
    question: str
    focus_topic: str
    student_answer: str
    technical_score: float | None = None
    communication_score: float | None = None
    technical_feedback: str
    communication_feedback: str
    ideal_answer_points: list[str] = []
    is_answered: bool


class InterviewFinalReport(BaseModel):
    summary: str = ""
    strengths: list[str] = []
    improvements: list[str] = []
    next_steps: list[str] = []


class InterviewSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_type: str
    difficulty: str
    target_role: str
    total_questions: int
    status: str
    overall_score: float | None = None
    technical_score: float | None = None
    communication_score: float | None = None
    final_report: InterviewFinalReport | None = None
    model_used: str
    created_at: datetime
    turns: list[InterviewTurnOut] = []


# ---------------- AI Project Recommendations ----------------


class ProjectRecommendRequest(BaseModel):
    skills: str = Field(..., min_length=2, max_length=300)
    interests: str = Field(..., min_length=2, max_length=300)
    experience_level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    career_goal: str = Field(default="", max_length=180)


class ProjectRecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    problem_statement: str
    technologies: list[str]
    features: list[str]
    difficulty: str
    development_roadmap: list[str]
    github_repo_name: str
    github_url: str
    github_stars: int
    github_verified: bool
    skills_input: str
    interests_input: str
    experience_level: str
    career_goal: str
    created_at: datetime
